"""Replay a predeclared zero-event study and report both input fingerprints."""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from oma.zero_event import Observation, Plan, assess, minimum_units


def _fraction(value: object) -> Fraction:
    if not isinstance(value, str):
        raise ValueError("probability inputs must be decimal or rational strings")
    return Fraction(value)


def replay(plan_raw: bytes, observations_raw: bytes) -> dict[str, object]:
    data = json.loads(plan_raw)
    evidence = data.pop("evidence")
    if evidence != "synthetic":
        raise ValueError("this replay is for synthetic evidence only")
    if not isinstance(data["units"], list):
        raise ValueError("the fixed roster must be an explicit list")
    data["units"] = tuple(data["units"])
    data["target"] = _fraction(data["target"])
    data["alpha"] = _fraction(data["alpha"])
    plan = Plan(**data)
    observed = json.loads(observations_raw)
    if not isinstance(observed, list):
        raise ValueError("observations must be an explicit list")
    assessment = assess(plan, tuple(Observation(**row) for row in observed))
    return {
        "evidence": evidence,
        "plan_sha256": sha256(plan_raw).hexdigest(),
        "observations_sha256": sha256(observations_raw).hexdigest(),
        "medium": plan.medium,
        "profile": plan.profile,
        "event": plan.event,
        "exposure_seconds": plan.exposure_seconds,
        "alpha": str(plan.alpha),
        "target": str(plan.target),
        "minimum_units": minimum_units(plan.target, plan.alpha),
        "assessment": asdict(assessment),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.plan.read_bytes(), args.observations.read_bytes())
    except (ArithmeticError, AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
