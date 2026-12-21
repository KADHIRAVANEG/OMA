"""Generate a planned Gigabit run sheet; no hardware or live captures are used."""

import argparse
import csv
import json
import sys
from dataclasses import asdict

from oma.pilot_run_sheet import RunPlan, draft, planned_moments

_US = 1_000_000


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_prefix")
    parser.add_argument("--first", choices=("copper", "fiber"), required=True)
    parser.add_argument("--pairs", type=int, required=True)
    for label in (
        "window",
        "setup",
        "copper-to-fiber",
        "fiber-to-copper",
        "same-medium-gap",
        "between-blocks",
        "session-limit",
    ):
        parser.add_argument(f"--{label}-s", type=int, required=True)
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    args = parser.parse_args()
    try:
        plan = RunPlan(
            args.run_prefix,
            args.pairs,
            args.first,
            args.window_s * _US,
            args.setup_s * _US,
            args.copper_to_fiber_s * _US,
            args.fiber_to_copper_s * _US,
            args.same_medium_gap_s * _US,
            args.between_blocks_s * _US,
            args.session_limit_s * _US,
        )
        rows = draft(plan)
        moments = planned_moments(rows)
    except ValueError as exc:
        parser.error(str(exc))
    if args.format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            [
                "half_id",
                "slot",
                "medium",
                "planned_run_id",
                "planned_start_offset_us",
                "planned_end_offset_us",
                "actual_start_us",
                "actual_end_us",
                "actual_capture_id",
                "outcome_or_reason",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.half_id,
                    row.slot,
                    row.medium,
                    row.run_id,
                    row.planned_start_us,
                    row.planned_end_us,
                    "",
                    "",
                    "",
                    "",
                ]
            )
        return
    print(
        json.dumps(
            {
                "classification": "planned_only",
                "plan": asdict(plan),
                "required_us": plan.required_us,
                "unallocated_us": plan.session_limit_us - plan.required_us,
                "planned_moments": [
                    {
                        "half_id": block,
                        "fiber_minus_copper_min": str(one),
                        "fiber_minus_copper_min_sq": str(two),
                    }
                    for block, one, two in moments
                ],
                "slots": [asdict(row) for row in rows],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
