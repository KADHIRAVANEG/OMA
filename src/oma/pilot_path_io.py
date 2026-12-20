"""Replay synthetic Gigabit physical-path evidence without touching switches."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_path import Design, End, Fixed, Link, Slot, Witness, audit
from oma.pilot_replay_suite import load_json


def _medium(m: object) -> Literal["copper", "fiber"]:
    if m == "copper":
        return "copper"
    if m == "fiber":
        return "fiber"
    raise ValueError("unknown medium")


def _end(v: object) -> End:
    z = fields(v, "switch port kind module")
    if z["kind"] not in ("cage", "native"):
        raise ValueError("unknown interface kind")
    raw = z["module"]
    return End(
        label(z["switch"]),
        label(z["port"]),
        "cage" if z["kind"] == "cage" else "native",
        None if raw is None else label(raw),
    )


def _link(v: object) -> Link:
    z = fields(v, "medium left right link")
    return Link(_medium(z["medium"]), _end(z["left"]), _end(z["right"]), label(z["link"]))


def _fixed(v: object) -> Fixed:
    z = fields(v, "meter access_a access_b traffic_profile")
    return Fixed(
        label(z["meter"]), label(z["access_a"]), label(z["access_b"]), label(z["traffic_profile"])
    )


def _slot(v: object) -> Slot:
    z = fields(v, "capture medium span_us epoch")
    start, end = pair(z["span_us"])
    return Slot(label(z["capture"]), _medium(z["medium"]), start, end, label(z["epoch"]))


def _w(v: object) -> Witness:
    z = fields(v, "witness slot link fixed")
    return Witness(label(z["witness"]), _slot(z["slot"]), _link(z["link"]), _fixed(z["fixed"]))


def replay(v: object) -> dict[str, object]:
    d = fields(v, "schema evidence design slots witnesses")
    if type(d["schema"]) is not int or d["schema"] != 1 or d["evidence"] != "synthetic":
        raise ValueError("only synthetic schema 1 is supported")
    spec = fields(d["design"], "copper fiber fixed pairing")
    mode = spec["pairing"]
    if mode not in ("same_cages", "configured_systems"):
        raise ValueError("unknown comparison basis")
    design = Design(
        _link(spec["copper"]),
        _link(spec["fiber"]),
        _fixed(spec["fixed"]),
        "same_cages" if mode == "same_cages" else "configured_systems",
    )
    slots, rows = d["slots"], d["witnesses"]
    if not isinstance(slots, list) or not isinstance(rows, list):
        raise ValueError("expected explicit slot and witness arrays")
    result = audit(design, tuple(_slot(s) for s in slots), tuple(_w(w) for w in rows))
    return {
        "evidence": "synthetic",
        "schema": 1,
        "pairing": design.pairing,
        "captures": [asdict(out) for out in result],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        out = replay(load_json(args.input))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
