"""Strict scenario loading with explicit parameter provenance."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from yaml.nodes import MappingNode

from oma.models import Link
from oma.topology import Flow, make_topology


class _ScenarioLoader(yaml.SafeLoader):
    """Explicit YAML mappings: do not silently overwrite earlier assumptions."""

    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[Any, Any]:
        # Merge keys introduce inherited values/precedence, contrary to explicit
        # scenario assumptions. Reject before PyYAML flattens them.
        keys: set[Any] = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                raise ValueError("YAML merge keys are not allowed in scenarios")
            key = self.construct_object(key_node, deep=deep)
            try:
                if key in keys:
                    raise ValueError(f"duplicate scenario field: {key!r}")
                keys.add(key)
            except TypeError as error:
                raise ValueError("unhashable scenario mapping key") from error
        return super().construct_mapping(node, deep=deep)


@dataclass(frozen=True)
class Scenario:
    name: str
    links: dict[str, Link]
    endpoints: dict[str, tuple[str, str]]
    provenance: dict[str, Any]
    topology: dict[str, Any]


def _nonblank_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load(path: Path) -> Scenario:
    """Reject unknown keys and missing assumptions rather than silently defaulting."""
    try:
        data = yaml.load(path.read_text(), Loader=_ScenarioLoader)
        if not isinstance(data, dict) or set(data) != {
            "schema_version",
            "name",
            "links",
            "provenance",
            "topology",
        }:
            raise ValueError("expected schema_version, name, links, provenance, topology")
        if (
            type(data["schema_version"]) is not int
            or data["schema_version"] != 1
            or not isinstance(data["name"], str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", data["name"])
        ):
            raise ValueError("invalid schema_version or name")
        provenance = data["provenance"]
        if (
            not isinstance(provenance, dict)
            or provenance.get("classification")
            not in {"engineering_assumption", "hypothetical_exploration", "published_reference"}
            or not _nonblank_text(provenance.get("rationale"))
        ):
            raise ValueError("explicit provenance classification and rationale required")
        if provenance["classification"] == "published_reference" and not _nonblank_text(
            provenance.get("source")
        ):
            raise ValueError("published parameters require a source")
        links = {}
        endpoints = {}
        for key, value in data["links"].items():
            if (
                not isinstance(key, str)
                or not key
                or set(value) != {"source", "destination", "parameters"}
            ):
                raise ValueError("links require ID, source, destination, parameters")
            if not all(isinstance(value[x], str) and value[x] for x in ("source", "destination")):
                raise ValueError("endpoints must be nonempty strings")
            if value["source"] == value["destination"]:
                raise ValueError("link endpoints must differ")
            links[key] = Link(**value["parameters"])
            endpoints[key] = (value["source"], value["destination"])
        if not links:
            raise ValueError("at least one link required")
        topology = data["topology"]
        if set(topology) != {"kind", "endpoints", "link_id", "flows", "failed_edges"}:
            raise ValueError("invalid topology fields")
        graph = make_topology(topology["kind"], topology["endpoints"])
        if topology["link_id"] not in links:
            raise ValueError("unknown topology link_id")
        for value in topology["flows"]:
            flow = Flow(**value)
            if flow.source not in graph or flow.target not in graph:
                raise ValueError("unknown flow endpoint")
        return Scenario(data["name"], links, endpoints, provenance, topology)
    except (TypeError, KeyError, AttributeError, yaml.YAMLError) as error:
        raise ValueError(f"{path}: invalid scenario: {error}") from error
