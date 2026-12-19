"""Strict JSON replay of offline aperture evidence, not a vendor export parser."""

import argparse
import json
from pathlib import Path

from oma.meter_aperture import (
    Aperture,
    Bounds,
    coverage,
    full_window_energy,
    full_window_mean_uw,
)
from oma.meter_coverage import MeterInterval as Span


def _record(value: object, keys: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(keys.split()):
        raise ValueError("expected exactly these fields: " + keys)
    return value


def _pair(value: object) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected a two-integer array")
    a, b = value
    if type(a) is not int or type(b) is not int:
        raise ValueError("expected a two-integer array")
    return a, b


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected text evidence identifier")
    return value


def replay(value: object) -> dict[str, object]:
    """Emit exact bounds and an auditable gap roster."""
    root = _record(value, "scope accepted_us rows uncovered_power_uw")
    raw = root["rows"]
    if not isinstance(raw, list):
        raise ValueError("rows must be an array")
    rows = []
    for item in raw:
        row = _record(item, "token scope actual_us energy_pj power_uw")
        rows.append(
            Aperture(
                _text(row["token"]),
                _text(row["scope"]),
                Span(*_pair(row["actual_us"])),
                Bounds(*_pair(row["energy_pj"])),
                Bounds(*_pair(row["power_uw"])),
            )
        )
    result = coverage(Span(*_pair(root["accepted_us"])), _text(root["scope"]), tuple(rows))
    gap_raw = root["uncovered_power_uw"]
    gap_power = Bounds(*_pair(gap_raw)) if gap_raw is not None else None
    total = full_window_energy(result, gap_power)
    mean = full_window_mean_uw(result, gap_power)
    return {
        "observed_pj": [result.observed_pj.lower, result.observed_pj.upper],
        "uncovered_us": [[item.start_us, item.end_us] for item in result.uncovered],
        "full_window_pj": [total.lower, total.upper] if total is not None else None,
        "full_window_mean_uw": [[x.numerator, x.denominator] for x in mean] if mean else None,
        "basis": (
            "no_aperture_evidence"
            if len(result.uncovered) == 1 and result.uncovered[0] == result.accepted
            else "aperture_evidence"
        ),
    }


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(
            args.input.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys
        )
        result = replay(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
