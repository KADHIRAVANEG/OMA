"""Replay a synthetic directional calibration screen, not raw bench observations."""

import argparse
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from oma.directional_calibration import (
    CalibrationPlan,
    Decision,
    HoldoutPlan,
    Sample,
    assess,
    assess_holdout,
)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data: dict[str, object] = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate field: {key}")
        data[key] = value
    return data


def _fraction(value: object) -> Fraction:
    if not isinstance(value, str):
        raise ValueError("watt values must be decimal or rational strings")
    return Fraction(value)


def _sample(row: object) -> Sample:
    if not isinstance(row, dict):
        raise ValueError("sample must be an object")
    normalized = dict(row)
    power = normalized.get("power_w")
    if not isinstance(power, list) or len(power) != 2:
        raise ValueError("sample power requires two bounds")
    normalized["power_w"] = (_fraction(power[0]), _fraction(power[1]))
    return Sample(**normalized)


def _result(decision: Decision) -> dict[str, object]:
    return {
        "status": decision.status,
        "reasons": list(decision.reasons),
        "residual_w": (
            [str(value) for value in decision.residual_w]
            if decision.residual_w is not None
            else None
        ),
    }


def replay(raw: bytes) -> dict[str, object]:
    data = json.loads(raw, object_pairs_hook=_unique_object)
    if not isinstance(data, dict) or set(data) != {"evidence", "plan", "samples", "holdout"}:
        raise ValueError("expected evidence, plan, samples and holdout")
    if data["evidence"] != "synthetic":
        raise ValueError("only synthetic fixtures are accepted")
    plan_fields = data["plan"]
    if not isinstance(plan_fields, dict) or not isinstance(data["samples"], list):
        raise ValueError("plan must be an object and samples a list")
    holdout_fields = data["holdout"]
    if not isinstance(holdout_fields, dict) or set(holdout_fields) != {"target", "sample"}:
        raise ValueError("holdout needs a target and a sample")
    plan = CalibrationPlan(**{**plan_fields, "margin_w": _fraction(plan_fields["margin_w"])})
    rows = tuple(_sample(row) for row in data["samples"])
    heldout = HoldoutPlan(**holdout_fields["target"])
    return {
        "evidence": "synthetic",
        "input_sha256": sha256(raw).hexdigest(),
        "interaction": _result(assess(plan, rows)),
        "holdout": _result(assess_holdout(plan, rows, heldout, _sample(holdout_fields["sample"]))),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        report = replay(args.fixture.read_bytes())
    except (ArithmeticError, KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
