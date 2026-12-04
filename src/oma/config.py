"""Strict scenario loading with explicit parameter provenance."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from oma.models import Link
from oma.topology import Flow, make_topology


@dataclass(frozen=True)
class Scenario:
    name: str
    links: dict[str, Link]
    endpoints: dict[str, tuple[str, str]]
    provenance: dict[str, Any]
    topology: dict[str, Any]


def load(path: Path) -> Scenario:
    """Reject unknown keys and missing assumptions rather than silently defaulting."""
    try:
        data = yaml.safe_load(path.read_text())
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
            or not provenance.get("rationale")
        ):
            raise ValueError("explicit provenance classification and rationale required")
        if provenance["classification"] == "published_reference" and not provenance.get("source"):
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
