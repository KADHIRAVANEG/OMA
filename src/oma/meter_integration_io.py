"""Replay a bounded integration-provenance example from synthetic input only."""

import argparse
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from oma.meter_counter import CounterReading
from oma.meter_coverage import MeterInterval
from oma.meter_integration import Bounds, RangeEvidence, Substitution, mean_power_w, qualify
from oma.paired_link import IntegerBounds


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate field: {key}")
        obj[key] = value
    return obj


def _powers(raw: object) -> Bounds:
    if not isinstance(raw, list) or len(raw) != 2 or not all(isinstance(x, str) for x in raw):
        raise ValueError("power bounds must be a pair of rational strings")
    return Fraction(raw[0]), Fraction(raw[1])


def _strings(values: Bounds | None) -> list[str] | None:
    return None if values is None else [str(v) for v in values]


def replay(raw: bytes) -> dict[str, object]:
    obj = json.loads(raw, object_pairs_hook=_object)
    keys = {"evidence", "range", "window", "start", "stop", "continuous", "substitutions"}
    if not isinstance(obj, dict) or set(obj) != keys or obj["evidence"] != "synthetic":
        raise ValueError("expected exact synthetic integration fixture")
    window = MeterInterval(*obj["window"])
    witness = RangeEvidence(window=window, **obj["range"])

    def endpoint(row: object) -> CounterReading:
        if not isinstance(row, dict):
            raise ValueError("counter endpoint must be an object")
        fields = dict(row)
        bounds = fields.pop("total_uj")
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError("counter needs two integer bounds")
        return CounterReading(total_uj=IntegerBounds(*bounds), **fields)

    marks = tuple(
        Substitution(
            row["id"],
            MeterInterval(*row["window"]),
            _powers(row["actual_w"]),
            _powers(row["inserted_w"]),
            row["source"],
        )
        for row in obj["substitutions"]
    )
    result = qualify(
        window,
        endpoint(obj["start"]),
        endpoint(obj["stop"]),
        witness,
        marks,
        continuous=obj["continuous"],
    )
    return {
        "evidence": "synthetic",
        "sha256": sha256(raw).hexdigest(),
        "status": result.status,
        "reasons": list(result.reasons),
        "correction_uj": _strings(result.additive_uj),
        "corrected_uj": _strings(result.corrected_uj),
        "mean_w": _strings(mean_power_w(result)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.fixture.read_bytes())
    except (ArithmeticError, KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
