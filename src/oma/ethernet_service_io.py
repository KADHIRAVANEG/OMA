"""Offline feasibility preflight for full-duplex UDP traffic plans."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from oma.capture_replay import read_object
from oma.ethernet_service import UdpFrame, direction_budget, stream_for_useful_rate

_FRAME_KEYS = {"udp_payload_octets", "ipv4_header_octets", "vlan_tag", "excluded_payload_octets"}


def _direction(row: Any, link_bps: int) -> dict[str, str]:
    if not isinstance(row, dict) or row.keys() != {"reserved_bps", "streams"}:
        raise ValueError("each direction needs reserved_bps and a streams array")
    settings = row["streams"]
    if not isinstance(settings, list):
        raise ValueError("streams must be an array")
    streams = []
    for entry in settings:
        if not isinstance(entry, dict) or entry.keys() != {"frame", "target_useful_bps"}:
            raise ValueError("each stream needs frame and target_useful_bps")
        frame = entry["frame"]
        if not isinstance(frame, dict) or not {"udp_payload_octets"} <= frame.keys() <= _FRAME_KEYS:
            raise ValueError("frame profile must identify the UDP payload and supported options")
        streams.append(stream_for_useful_rate(UdpFrame(**frame), entry["target_useful_bps"]))
    budget = direction_budget(tuple(streams), link_bps=link_bps, reserved_bps=row["reserved_bps"])
    return {
        "offered_wire_bps": str(budget.offered_wire_bps),
        "offered_useful_bps": str(budget.offered_useful_bps),
        "reserved_bps": str(budget.reserved_bps),
        "slack_bps": str(budget.slack_bps),
        "status": budget.status,
    }


def analyze(raw: bytes) -> dict[str, Any]:
    plan = read_object(raw)
    if plan.keys() != {"schema", "link_bps", "forward", "reverse"}:
        raise ValueError("expected JSON keys schema, link_bps, forward, reverse")
    if type(plan["schema"]) is not int or plan["schema"] != 1:
        raise ValueError("only traffic plan schema 1 is supported")
    return {
        "schema": 1,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "link_bps_per_direction": plan["link_bps"],
        "forward": _direction(plan["forward"], plan["link_bps"]),
        "reverse": _direction(plan["reverse"], plan["link_bps"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args(argv)
    try:
        report = analyze(args.plan.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
