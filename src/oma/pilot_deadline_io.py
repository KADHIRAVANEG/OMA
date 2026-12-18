"""Replay an explicitly declared packet deadline profile; no network activity."""

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import cast

from oma.pilot_deadline import (
    Basis,
    DeadlinePlan,
    PacketStamp,
    Plane,
    Stamp,
    StreamKey,
    TimeBounds,
    qualify_deadline,
)
from oma.receiver_evidence import SequenceSpan


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key}")
        result[key] = value
    return result


def _fields(value: object, names: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError(f"expected exactly these fields: {names}")
    return cast(dict[str, object], value)


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected an integer")
    return value


def _decode(raw: bytes, names: str) -> dict[str, object]:
    record = _fields(json.loads(raw.decode(), object_pairs_hook=_unique), names)
    if _integer(record["schema"]) != 1:
        raise ValueError("unsupported deadline replay schema")
    return record


def _text(value: object) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("expected a nonempty canonical text field")
    return value


def _array(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected an array")
    return value


def _pair(value: object) -> tuple[int, int]:
    row = _array(value)
    if len(row) != 2:
        raise ValueError("expected two integer endpoints")
    return _integer(row[0]), _integer(row[1])


def _plane(value: object) -> Plane:
    if value not in ("host", "wire"):
        raise ValueError("expected host or wire timestamp plane")
    return value


def _stream(value: object) -> StreamKey:
    data = _fields(value, "run_id stream_id direction")
    direction = data["direction"]
    if direction not in ("a_to_b", "b_to_a"):
        raise ValueError("invalid packet direction")
    return StreamKey(_text(data["run_id"]), _text(data["stream_id"]), direction)


def _stamp(value: object) -> Stamp:
    data = _fields(value, "time_us reference_id plane calibration_id")
    return Stamp(
        TimeBounds(*_pair(data["time_us"])),
        Basis(
            _text(data["reference_id"]),
            _plane(data["plane"]),
            None if data["calibration_id"] is None else _text(data["calibration_id"]),
        ),
    )


def _packet(value: object) -> PacketStamp:
    row = _fields(value, "sequence stamp")
    return PacketStamp(_integer(row["sequence"]), _stamp(row["stamp"]))


def replay(plan_raw: bytes, observations_raw: bytes) -> dict[str, object]:
    p = _decode(
        plan_raw, "schema stream expected reference_id plane deadline_us guard_us max_misses"
    )
    plan = DeadlinePlan(
        _stream(p["stream"]),
        SequenceSpan(*_pair(p["expected"])),
        _text(p["reference_id"]),
        _plane(p["plane"]),
        _integer(p["deadline_us"]),
        _integer(p["guard_us"]),
        _integer(p["max_misses"]),
    )
    data = _decode(observations_raw, "schema stream sender receiver complete_receiver_span")
    result = qualify_deadline(
        plan,
        stream=_stream(data["stream"]),
        tx=tuple(_packet(x) for x in _array(data["sender"])),
        rx=tuple(_packet(x) for x in _array(data["receiver"])),
        coverage=(
            None
            if data["complete_receiver_span"] is None
            else _stamp(data["complete_receiver_span"])
        ),
    )
    return {
        "schema": 1,
        "plan_sha256": hashlib.sha256(plan_raw).hexdigest(),
        "observations_sha256": hashlib.sha256(observations_raw).hexdigest(),
        "plan": asdict(plan),
        "deadline_service": asdict(result),
        "scope": "declared_direction_only_no_throughput_energy_or_phy_validation",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan_json", type=Path)
    parser.add_argument("observations_json", type=Path)
    args = parser.parse_args(argv)
    try:
        report = replay(args.plan_json.read_bytes(), args.observations_json.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
