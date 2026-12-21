"""Replay declared synthetic UDP receive observations without live traffic."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from oma.pilot_datagram import Message, Plan, Profile, Receive, receipt
from oma.pilot_leg_window_io import fields, label, pair
from oma.pilot_replay_suite import load_json


def _int(v: object) -> int:
    if type(v) is not int:
        raise ValueError("expected integer")
    return v


def _flag(v: object) -> bool | None:
    if v is not None and type(v) is not bool:
        raise ValueError("expected boolean or null flag")
    return v


def _profile(v: object) -> Profile:
    z = fields(v, "capture socket flow direction gro header_bytes")
    direction = z["direction"]
    setting = z["gro"]
    if direction not in ("ab", "ba") or setting not in ("on", "off", "unknown"):
        raise ValueError("unexpected direction or socket mode")
    mode: Literal["on", "off", "unknown"] = (
        "on" if setting == "on" else "off" if setting == "off" else "unknown"
    )
    return Profile(
        label(z["capture"]),
        label(z["socket"]),
        label(z["flow"]),
        "ab" if direction == "ab" else "ba",
        mode,
        _int(z["header_bytes"]),
    )


def _message(v: object) -> Message:
    z = fields(
        v,
        "witness profile copied_bytes reported_bytes payload_truncated control_truncated "
        "stride_bytes decoded_sequences",
    )
    stride = z["stride_bytes"]
    seq = z["decoded_sequences"]
    if seq is not None and not isinstance(seq, list):
        raise ValueError("expected array or null decoded identities")
    row = Receive(
        label(z["witness"]),
        _profile(z["profile"]),
        _int(z["copied_bytes"]),
        _int(z["reported_bytes"]),
        _flag(z["payload_truncated"]),
        _flag(z["control_truncated"]),
        None if stride is None else _int(stride),
    )
    return Message(row, None if seq is None else tuple(_int(x) for x in seq))


def replay(v: object) -> dict[str, object]:
    z = fields(v, "schema evidence profile sent messages collection_complete")
    if _int(z["schema"]) != 1 or z["evidence"] != "synthetic":
        raise ValueError("only synthetic schema 1 is supported")
    plan, rows, coverage = z["sent"], z["messages"], z["collection_complete"]
    if not isinstance(plan, list) or not isinstance(rows, list) or type(coverage) is not bool:
        raise ValueError("expected a roster, receive records and explicit full-coverage flag")
    result = receipt(
        Plan(_profile(z["profile"]), tuple(pair(x) for x in plan)),
        tuple(_message(v) for v in rows),
        collection_complete=coverage,
    )
    return {"schema": 1, "evidence": "synthetic", **asdict(result)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        report = replay(load_json(args.input))
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
