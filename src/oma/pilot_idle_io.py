"""Replay synthetic linked-idle evidence without contacting switches or hosts."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.pilot_idle import IdleWindow, LinkRecord, Workload, qualify
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json


def _int(v: object) -> int:
    if type(v) is not int:
        raise ValueError("expected integer")
    return v


def _count(v: object) -> int | None:
    return None if v is None else _int(v)


def _link(v: object) -> LinkRecord:
    r = fields(v, "witness capture endpoint epoch profile state start_us end_us")
    state = r["state"]
    if state != "linked" and state != "no_link":
        raise ValueError("only witnessed physical states can be asserted")
    return LinkRecord(
        label(r["witness"]),
        label(r["capture"]),
        label(r["endpoint"]),
        label(r["epoch"]),
        label(r["profile"]),
        "linked" if state == "linked" else "no_link",
        Bounds(*pair(r["start_us"])),
        Bounds(*pair(r["end_us"])),
    )


def _workload(v: object) -> Workload | None:
    if v is None:
        return None
    w = fields(
        v, "evidence capture epoch span_us offered_ab_b offered_ba_b delivered_ab_b delivered_ba_b"
    )
    start, end = pair(w["span_us"])
    return Workload(
        label(w["evidence"]),
        label(w["capture"]),
        label(w["epoch"]),
        start,
        end,
        _count(w["offered_ab_b"]),
        _count(w["offered_ba_b"]),
        _count(w["delivered_ab_b"]),
        _count(w["delivered_ba_b"]),
    )


def replay(v: object) -> dict[str, object]:
    x = fields(v, "schema evidence window links workload")
    if _int(x["schema"]) != 1 or x["evidence"] != "synthetic":
        raise ValueError("only synthetic schema 1 is supported")
    w = fields(x["window"], "capture epoch profile endpoints span_us")
    ports, links = w["endpoints"], x["links"]
    if not isinstance(ports, list) or len(ports) != 2 or not isinstance(links, list):
        raise ValueError("expected exactly two endpoints and a link record array")
    start, end = pair(w["span_us"])
    window = IdleWindow(
        label(w["capture"]),
        label(w["epoch"]),
        label(w["profile"]),
        (label(ports[0]), label(ports[1])),
        start,
        end,
    )
    result = qualify(window, tuple(_link(row) for row in links), _workload(x["workload"]))
    return {"schema": 1, "evidence": "synthetic", "capture": window.capture, **asdict(result)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = replay(load_json(args.input))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
