"""Replay declared leg timing and fixed-roster power evidence without hardware I/O."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import PlannedBlock, Roster, ordering
from oma.pilot_block_roster_io import _envelope, _fraction, _items, _record
from oma.pilot_leg_window import TwoSlots, Window, Witness
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json
from oma.pilot_timed_roster import compare, conditional_power, join_timing


def _plan(row: object, scope: str, epoch: str) -> TwoSlots:
    item = fields(row, "id block_us reference_us candidate_us min_gap_us")
    gap = item["min_gap_us"]
    if type(gap) is not int:
        raise ValueError("expected integer gap")
    return TwoSlots(
        PlannedBlock(label(item["id"]), MeterInterval(*pair(item["block_us"]))),
        scope,
        epoch,
        MeterInterval(*pair(item["reference_us"])),
        MeterInterval(*pair(item["candidate_us"])),
        gap,
    )


def _witness(value: object) -> Witness:
    row = fields(value, "capture epoch start_us end_us")
    return Witness(
        label(row["capture"]),
        label(row["epoch"]),
        Window(Bounds(*pair(row["start_us"])), Bounds(*pair(row["end_us"]))),
    )


def replay(value: object) -> dict[str, object]:
    data = fields(value, "scope clock_epoch planned outcomes witnesses envelopes")
    scope, epoch = label(data["scope"]), label(data["clock_epoch"])
    plans = tuple(_plan(row, scope, epoch) for row in _items(data["planned"]))
    roster = Roster(scope, tuple(plan.block for plan in plans))
    outcomes = tuple(_record(row, scope) for row in _items(data["outcomes"]))
    witnesses = tuple(_witness(row) for row in _items(data["witnesses"]))
    envelopes = tuple(_envelope(row) for row in _items(data["envelopes"]))
    rows = join_timing(roster, plans, outcomes, witnesses)
    power = compare(roster, plans, outcomes, witnesses)
    conditional = conditional_power(roster, plans, outcomes, witnesses, envelopes)
    return {
        "kind": "timed_fixed_roster",
        "blocks": [
            {
                "id": row.block,
                "captures": row.record.capture_ids if row.record else None,
                "service": row.record.service if row.record else None,
                "timing": asdict(row.timing) if row.timing else None,
                "eligible": row.eligible,
            }
            for row in rows
        ],
        **asdict(power),
        "roster_order": ordering(power.roster_mean_uw),
        "conditional_mean_uw": conditional.bound_uw,
        "conditional_order": ordering(conditional.bound_uw),
        "tie_threshold_uw": conditional.tie_uw,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = replay(load_json(args.input))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True, default=_fraction))


if __name__ == "__main__":
    main()
