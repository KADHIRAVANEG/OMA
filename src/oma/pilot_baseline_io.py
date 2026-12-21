"""Offline synthetic replay of paired linked-idle power admission."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.pilot_baseline import IdleInput, Meter, pair_baselines
from oma.pilot_idle_io import parse_link, parse_window, parse_workload
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_path_io import parse_design, parse_slot, parse_witness
from oma.pilot_replay_suite import load_json


def _rows(v: object) -> list[object]:
    if not isinstance(v, list):
        raise ValueError("expected evidence row array")
    return v


def _idle(v: object) -> IdleInput:
    d = fields(v, "window links workload")
    return IdleInput(
        parse_window(d["window"]),
        tuple(parse_link(x) for x in _rows(d["links"])),
        parse_workload(d["workload"]),
    )


def _meter(v: object) -> Meter:
    d = fields(v, "witness boundary slot mean_uw")
    return Meter(
        label(d["witness"]),
        label(d["boundary"]),
        parse_slot(d["slot"]),
        Bounds(*pair(d["mean_uw"])),
    )


def replay(v: object) -> dict[str, object]:
    d = fields(v, "schema evidence design slots paths idle meters")
    if type(d["schema"]) is not int or d["schema"] != 1 or d["evidence"] != "synthetic":
        raise ValueError("only synthetic schema 1 is supported")
    slots = _rows(d["slots"])
    if len(slots) != 2:
        raise ValueError("expected exactly two scheduled baseline legs")
    result = pair_baselines(
        parse_design(d["design"]),
        (parse_slot(slots[0]), parse_slot(slots[1])),
        tuple(parse_witness(w) for w in _rows(d["paths"])),
        tuple(_idle(w) for w in _rows(d["idle"])),
        tuple(_meter(w) for w in _rows(d["meters"])),
    )
    return {"schema": 1, "evidence": "synthetic", **asdict(result)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        result = replay(load_json(args.input))
    except (ValueError, OSError) as error:
        p.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
