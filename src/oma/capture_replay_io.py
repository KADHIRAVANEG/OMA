"""Replay a predeclared OMA pair from explicit sidecar/raw file pairs."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from oma.capture_identity import (
    BoundCapture,
    CapturedInput,
    CaptureIdentity,
    CaptureWindow,
    PairPlan,
    TrialPlan,
)
from oma.capture_replay import compare_captures, read_object
from oma.meter_coverage import MeterInterval


def _fields(value: Any, required: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict) or value.keys() != required:
        raise ValueError("expected JSON fields: " + ", ".join(sorted(required)))
    return value


def _interval(value: Any) -> MeterInterval:
    return MeterInterval(**_fields(value, {"start_us", "end_us"}))


def _capture(value: Any) -> CaptureWindow:
    row = _fields(value, {"identity", "local", "offset_to_trial_us"})
    identity = _fields(
        row["identity"], {"session", "run", "role", "medium", "boundary", "clock", "epoch"}
    )
    return CaptureWindow(
        CaptureIdentity(**identity), _interval(row["local"]), row["offset_to_trial_us"]
    )


def _trial(value: Any) -> TrialPlan:
    row = _fields(value, {"common", "captures"})
    if not isinstance(row["captures"], list):
        raise ValueError("expected captures array in trial plan")
    return TrialPlan(_interval(row["common"]), tuple(_capture(c) for c in row["captures"]))


def _v1(row: dict[str, Any]) -> None:
    if type(row["schema"]) is not int or row["schema"] != 1:
        raise ValueError("only schema version 1 is supported")


def read_pair(raw: bytes) -> PairPlan:
    row = _fields(read_object(raw), {"schema", "copper", "optical"})
    _v1(row)
    return PairPlan(_trial(row["copper"]), _trial(row["optical"]))


def read_binding(raw: bytes) -> BoundCapture:
    row = _fields(read_object(raw), {"schema", "window", "sha256_hex"})
    _v1(row)
    return BoundCapture(_capture(row["window"]), row["sha256_hex"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument(
        "--copper", nargs=2, action="append", metavar=("SIDECAR", "RAW"), required=True
    )
    parser.add_argument(
        "--optical", nargs=2, action="append", metavar=("SIDECAR", "RAW"), required=True
    )
    parser.add_argument("--minimum-bps", type=int, required=True)
    parser.add_argument("--tolerance-ppm", type=int, required=True)
    args = parser.parse_args(argv)

    def load(paths: list[list[str]]) -> tuple[CapturedInput, ...]:
        return tuple(
            CapturedInput(read_binding(Path(sidecar).read_bytes()), Path(raw).read_bytes())
            for sidecar, raw in paths
        )

    try:
        plan_bytes = args.plan.read_bytes()
        plan = read_pair(plan_bytes)
        copper = load(args.copper)
        optical = load(args.optical)
        decision = compare_captures(
            plan, copper, optical, minimum_bps=args.minimum_bps, tolerance_ppm=args.tolerance_ppm
        )
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    print(
        json.dumps(
            {
                "schema": 1,
                "plan_sha256": hashlib.sha256(plan_bytes).hexdigest(),
                "verified_capture_sha256": {
                    leg[0].binding.window.identity.run: {
                        item.binding.window.identity.role: item.binding.sha256_hex for item in leg
                    }
                    for leg in (copper, optical)
                },
                "minimum_bps": args.minimum_bps,
                "tolerance_ppm": args.tolerance_ppm,
                "outcome": decision.outcome,
                "reasons": decision.reasons,
                "copper_pj_per_bit": (
                    list(map(str, decision.copper_pj_per_bit))
                    if decision.copper_pj_per_bit
                    else None
                ),
                "optical_pj_per_bit": (
                    list(map(str, decision.optical_pj_per_bit))
                    if decision.optical_pj_per_bit
                    else None
                ),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
