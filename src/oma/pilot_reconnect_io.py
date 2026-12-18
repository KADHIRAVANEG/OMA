"""Replay a predeclared reconnect plan and retained observations, entirely offline."""

import argparse
import hashlib
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from typing import cast

from oma.paired_link import IntegerBounds
from oma.pilot_drift import Medium, TimedWindow
from oma.pilot_history import LinkEvent, ObservedSpan
from oma.pilot_reconnect import (
    BenchWindow,
    ReconnectAttempt,
    ShakedownBudget,
    ShakedownPlan,
    Stratum,
    shakedown,
)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key}")
        result[key] = value
    return result


def _fields(value: object, names: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError(f"expected fields {names}")
    return cast(dict[str, object], value)


def _decode(raw: bytes, names: str) -> dict[str, object]:
    result = _fields(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique), names)
    if _int(result["schema"]) != 1:
        raise ValueError("unsupported shakedown schema")
    return result


def _int(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected integer field")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("expected canonical text field")
    return value


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected an array")
    return value


def _medium(value: object) -> Medium:
    if value not in ("copper", "fiber"):
        raise ValueError("expected copper or fiber")
    return value


def _pair(value: object) -> tuple[int, int]:
    values = _list(value)
    if len(values) != 2:
        raise ValueError("expected two integer bounds")
    return _int(values[0]), _int(values[1])


def _stratum(value: object) -> Stratum:
    row = _fields(value, "medium profile")
    return Stratum(_medium(row["medium"]), _text(row["profile"]))


def _plan(raw: bytes) -> ShakedownPlan:
    data = _decode(
        raw, "schema strata minimum_per_stratum settle_us budget setup_id boundary_id clock_id"
    )
    budget = _fields(data["budget"], "minimum_effect_mw acceptable_reconnect_mw")
    return ShakedownPlan(
        tuple(_stratum(x) for x in _list(data["strata"])),
        _int(data["minimum_per_stratum"]),
        _int(data["settle_us"]),
        ShakedownBudget(_int(budget["minimum_effect_mw"]), _int(budget["acceptable_reconnect_mw"])),
        _text(data["setup_id"]),
        _text(data["boundary_id"]),
        _text(data["clock_id"]),
    )


def _window(value: object) -> BenchWindow:
    data = _fields(
        value,
        "run_id medium profile setup_id boundary_id clock_id interval_us duration_bounds_us "
        "energy_bounds_uj service",
    )
    service = data["service"]
    if service not in ("linked_idle", "qualified_load", "unknown"):
        raise ValueError("expected explicit service evidence")
    a, b = _pair(data["interval_us"])
    return BenchWindow(
        TimedWindow(_text(data["run_id"]), _medium(data["medium"]), a, b),
        _text(data["profile"]),
        _text(data["setup_id"]),
        _text(data["boundary_id"]),
        _text(data["clock_id"]),
        None
        if data["energy_bounds_uj"] is None
        else IntegerBounds(*_pair(data["energy_bounds_uj"])),
        IntegerBounds(*_pair(data["duration_bounds_us"])),
        service,
    )


def _event(value: object) -> LinkEvent:
    data = _fields(value, "event_id interval_us after")
    a, b = _pair(data["interval_us"])
    return LinkEvent(
        _text(data["event_id"]), a, b, None if data["after"] is None else _medium(data["after"])
    )


def _attempt(value: object) -> ReconnectAttempt:
    data = _fields(value, "attempt_id before after events observed_span_us physical_reconnect_id")
    span, witness = data["observed_span_us"], data["physical_reconnect_id"]
    return ReconnectAttempt(
        _text(data["attempt_id"]),
        _window(data["before"]),
        _window(data["after"]),
        tuple(_event(x) for x in _list(data["events"])),
        None if span is None else ObservedSpan(*_pair(span)),
        None if witness is None else _text(witness),
    )


def replay(plan_bytes: bytes, observation_bytes: bytes) -> dict[str, object]:
    plan = _plan(plan_bytes)
    document = _decode(observation_bytes, "schema attempts")
    observations = tuple(_attempt(item) for item in _list(document["attempts"]))
    return {
        "schema": 1,
        "plan_sha256": hashlib.sha256(plan_bytes).hexdigest(),
        "observations_sha256": hashlib.sha256(observation_bytes).hexdigest(),
        "declared_plan": asdict(plan),
        "result": asdict(shakedown(plan, observations)),
        "scope": "observed_same_medium_controls_only_no_media_ranking_or_hardware_validation",
    }


def _encode_exact(value: object) -> str:
    if isinstance(value, Fraction):
        return str(value)
    raise TypeError("unexpected result value")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan_json", type=Path)
    parser.add_argument("observations_json", type=Path)
    args = parser.parse_args(argv)
    try:
        result = replay(args.plan_json.read_bytes(), args.observations_json.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, default=_encode_exact, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
