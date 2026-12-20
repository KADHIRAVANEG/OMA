"""Replay explicit slot and capture endpoint bounds from a synthetic JSON record."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import BlockRecord, PlannedBlock
from oma.pilot_leg_window import TwoSlots, Window, Witness, assess
from oma.pilot_replay_suite import load_json


def fields(value: object, keys: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(keys.split()):
        raise ValueError("expected fields: " + keys)
    return value


def pair(value: object) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected integer pair")
    a, b = value
    if type(a) is not int or type(b) is not int:
        raise ValueError("expected integer pair")
    return a, b


def label(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected text identity")
    return value


def replay(value: object) -> dict[str, object]:
    root = fields(
        value, "scope epoch block block_us reference_us candidate_us gap_us captures witnesses"
    )
    scope, epoch, block = label(root["scope"]), label(root["epoch"]), label(root["block"])
    minimum = root["gap_us"]
    if type(minimum) is not int:
        raise ValueError("expected integer minimum gap")
    plan = TwoSlots(
        PlannedBlock(block, MeterInterval(*pair(root["block_us"]))),
        scope,
        epoch,
        MeterInterval(*pair(root["reference_us"])),
        MeterInterval(*pair(root["candidate_us"])),
        minimum,
    )
    ids, raw = root["captures"], root["witnesses"]
    if not isinstance(ids, list) or len(ids) != 2 or not isinstance(raw, list):
        raise ValueError("expected ordered capture pair and a witness array")
    # The timing replay does not assert that application service was observed.
    outcome = BlockRecord(block, scope, "unknown", (label(ids[0]), label(ids[1])), None)
    evidence = []
    for row in raw:
        item = fields(row, "capture epoch start_us end_us")
        evidence.append(
            Witness(
                label(item["capture"]),
                label(item["epoch"]),
                Window(Bounds(*pair(item["start_us"])), Bounds(*pair(item["end_us"]))),
            )
        )
    return {"kind": "timing_only", **asdict(assess(plan, outcome, tuple(evidence)))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = replay(load_json(args.input))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
