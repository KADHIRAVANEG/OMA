"""Replay a fixed-roster pilot audit; input qualification remains external."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import (
    BlockRecord,
    MissingMeterEnvelope,
    PlannedBlock,
    Roster,
    audit,
    ordering,
    sensitivity,
    tie_threshold,
)
from oma.pilot_meter_leg import (
    Arm,
    Boundary,
    Leg,
    Lineage,
    MissingMeterLeg,
    SurvivingMeterLeg,
    bind_lineage,
)


def _items(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected JSON array")
    return value


def _fields(value: object, keys: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(keys.split()):
        raise ValueError(f"expected fields: {keys}")
    return value


def _pair(value: object) -> tuple[int, int]:
    seq = _items(value)
    if len(seq) != 2:
        raise ValueError("expected integer pair")
    a, b = seq
    if type(a) is not int or type(b) is not int:
        raise ValueError("expected integer pair")
    return a, b


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected text identity or rationale")
    return value


def _arm(value: object) -> Arm:
    if value == "candidate":
        return "candidate"
    if value == "reference":
        return "reference"
    raise ValueError("invalid comparison arm")


def _boundary(value: object) -> Boundary:
    data = _fields(value, "plane duration_us")
    duration = data["duration_us"]
    if type(duration) is not int:
        raise ValueError("expected integer boundary duration")
    return Boundary(_text(data["plane"]), duration)


def parse_lineage(value: object) -> Lineage:
    row = _fields(value, "id scope retained missing")
    block, scope = _text(row["id"]), _text(row["scope"])
    a = _fields(row["retained"], "arm capture boundary record power_uw")
    b = _fields(row["missing"], "arm capture boundary source rationale power_uw")
    return Lineage(
        SurvivingMeterLeg(
            Leg(block, scope, _arm(a["arm"]), _text(a["capture"])),
            _boundary(a["boundary"]),
            _text(a["record"]),
            Bounds(*_pair(a["power_uw"])),
        ),
        MissingMeterLeg(
            Leg(block, scope, _arm(b["arm"]), _text(b["capture"])),
            _boundary(b["boundary"]),
            _text(b["source"]),
            _text(b["rationale"]),
            Bounds(*_pair(b["power_uw"])),
        ),
    )


def _planned(value: object) -> PlannedBlock:
    data = _fields(value, "id span_us")
    return PlannedBlock(_text(data["id"]), MeterInterval(*_pair(data["span_us"])))


def _record(value: object, scope: str) -> BlockRecord:
    data = _fields(value, "id scope service captures delta_uw")
    if _text(data["scope"]) != scope:
        raise ValueError("foreign evidence scope")
    state = data["service"]
    if state != "met" and state != "failed" and state != "unknown":
        raise ValueError("invalid service state")
    captures = None
    if data["captures"] is not None:
        entries = _items(data["captures"])
        if len(entries) != 2:
            raise ValueError("expected two capture IDs")
        captures = _text(entries[0]), _text(entries[1])
    delta = None if data["delta_uw"] is None else Bounds(*_pair(data["delta_uw"]))
    return BlockRecord(_text(data["id"]), scope, state, captures, delta)


def _envelope(value: object) -> MissingMeterEnvelope:
    data = _fields(value, "id scope delta_uw rationale")
    return MissingMeterEnvelope(
        _text(data["id"]),
        _text(data["scope"]),
        Bounds(*_pair(data["delta_uw"])),
        _text(data["rationale"]),
    )


def replay(value: object) -> dict[str, object]:
    with_lineage = isinstance(value, dict) and "lineage" in value
    fields = "scope planned outcomes envelopes"
    data = _fields(value, fields + (" lineage" if with_lineage else ""))
    scope = _text(data["scope"])
    roster = Roster(scope, tuple(_planned(row) for row in _items(data["planned"])))
    outcomes = tuple(_record(row, scope) for row in _items(data["outcomes"]))
    envelopes = tuple(_envelope(row) for row in _items(data["envelopes"]))
    summary = audit(roster, outcomes)
    pairs = (
        bind_lineage(outcomes, tuple(parse_lineage(e) for e in _items(data["lineage"])))
        if with_lineage
        else ()
    )
    supplied = (*envelopes, *(entry.derive(outcome) for entry, outcome in pairs))
    hypothetical = sensitivity(roster, outcomes, supplied)
    return {
        **asdict(summary),
        **(
            {"lineage": [entry.provenance(outcome) for entry, outcome in pairs]}
            if with_lineage
            else {}
        ),
        "planned_count": len(roster.blocks),
        "conditional_mean_uw": hypothetical if supplied else None,
        "tie_threshold_uw": tie_threshold(roster, outcomes),
        "observed_order": ordering(summary.observed_mean_uw),
        "roster_order": ordering(summary.roster_mean_uw),
        "conditional_order": ordering(hypothetical) if supplied else "unavailable",
    }


def _fraction(value: object) -> list[int]:
    if isinstance(value, Fraction):
        return [value.numerator, value.denominator]
    raise TypeError(f"unexpected output: {type(value).__name__}")


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=_unique)
        result = replay(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True, default=_fraction))


if __name__ == "__main__":
    main()
