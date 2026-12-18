"""Analyze retained counter snapshots without accessing a live host or interface."""

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal, cast

from oma.pilot_counter import (
    CounterIdentity,
    CounterRepresentation,
    CounterSample,
    ReadTime,
    TrialTime,
    assess_counter,
)
from oma.proc_udp_counter import read_rcvbuf_errors


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def _unexpected_constant(value: str) -> object:
    raise ValueError(f"unsupported JSON constant: {value}")


def _fields(value: object, fields: str) -> dict[str, object]:
    expected = set(fields.split())
    if not isinstance(value, dict) or value.keys() != expected:
        raise ValueError(f"expected exactly these fields: {fields}")
    return cast(dict[str, object], value)


def _text(value: object) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("expected a nonempty canonical string")
    return value


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected an integer; booleans and decimals are not accepted")
    return value


def _optional_int(value: object) -> int | None:
    return None if value is None else _integer(value)


def _optional_text(value: object) -> str | None:
    return None if value is None else _text(value)


def _sample(value: object) -> CounterSample:
    sample = _fields(value, "identity epoch clock value")
    identity = _fields(sample["identity"], "run_id host_id scope scope_id source counter")
    scope = _text(identity["scope"])
    if scope not in ("namespace", "interface", "socket"):
        raise ValueError("unknown counter scope")
    clock = _fields(sample["clock"], "id earliest_us latest_us")
    return CounterSample(
        CounterIdentity(
            _text(identity["run_id"]),
            _text(identity["host_id"]),
            cast(Literal["namespace", "interface", "socket"], scope),
            _text(identity["scope_id"]),
            _text(identity["source"]),
            _text(identity["counter"]),
        ),
        _optional_text(sample["epoch"]),
        ReadTime(_text(clock["id"]), _integer(clock["earliest_us"]), _integer(clock["latest_us"])),
        _optional_int(sample["value"]),
    )


def replay(raw: bytes) -> dict[str, object]:
    record = _fields(
        json.loads(
            raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_unexpected_constant
        ),
        "schema trial representation before after",
    )
    if _integer(record["schema"]) != 1:
        raise ValueError("unsupported pilot counter schema")
    declaration = _fields(record["representation"], "width_bits basis max_events max_events_basis")
    model = CounterRepresentation(
        _optional_int(declaration["width_bits"]),
        _text(declaration["basis"]),
        _optional_int(declaration["max_events"]),
        _optional_text(declaration["max_events_basis"]),
    )
    trial = _fields(record["trial"], "run_id clock_id start_us end_us")
    window = TrialTime(
        _text(trial["clock_id"]), _integer(trial["start_us"]), _integer(trial["end_us"])
    )
    before, after = _sample(record["before"]), _sample(record["after"])
    result = assess_counter(before, after, window, model, trial_run_id=_text(trial["run_id"]))
    return {
        "schema": 1,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "trial": trial,
        "before_identity": asdict(before.identity),
        "after_identity": asdict(after.identity),
        "declared_representation": asdict(model),
        "scoped_evidence": asdict(result),
        "inference": "counter_scope_only_not_flow_attribution_link_health_or_phy_ber",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("replay", help="screen a declared pair of retained snapshots").add_argument(
        "input", type=Path
    )
    commands.add_parser(
        "extract-snmp", help="read the IPv4 UDP field from retained text"
    ).add_argument("input", type=Path)
    args = parser.parse_args(argv)
    try:
        raw = args.input.read_bytes()
        if args.command == "replay":
            result = replay(raw)
        else:
            result = {
                "schema": 1,
                "input_sha256": hashlib.sha256(raw).hexdigest(),
                "source_field": "Udp:RcvbufErrors",
                "scope": "captured_network_namespace",
                "value": read_rcvbuf_errors(raw.decode("utf-8")),
            }
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
