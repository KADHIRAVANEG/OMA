"""Replay a declared traffic-host roster and normalized Linux clock records."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.pilot_linux_clock import (
    ClockBracket,
    ClockRead,
    ClockSession,
    ReadPair,
    ServiceWindow,
    SuspendBounds,
    combine_hosts,
    service_bounds,
)
from oma.pilot_replay_suite import load_json


def _fields(value: object, labels: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(labels.split()):
        raise ValueError("expected fields: " + labels)
    return value


def _integer(value: object) -> int:
    if type(value) is not int:
        raise ValueError("expected integer nanoseconds")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected session identifier")
    return value


def _session(value: object) -> ClockSession:
    s = _fields(value, "host boot namespace capture")
    return ClockSession(
        _text(s["host"]), _text(s["boot"]), _text(s["namespace"]), _text(s["capture"])
    )


def _read(value: object) -> ClockRead:
    row = _fields(value, "session monotonic_before_ns boottime_ns monotonic_after_ns")
    return ClockRead(
        _session(row["session"]),
        ClockBracket(
            _integer(row["monotonic_before_ns"]),
            _integer(row["boottime_ns"]),
            _integer(row["monotonic_after_ns"]),
        ),
    )


def _pair(value: object) -> ReadPair | None:
    if value is None:
        return None
    p = _fields(value, "start stop")
    return ReadPair(_read(p["start"]), _read(p["stop"]))


def replay(value: object) -> dict[str, object]:
    root = _fields(value, "allowed_suspend_ns expected_sessions observations")
    roster, observations = root["expected_sessions"], root["observations"]
    if not isinstance(roster, list) or not isinstance(observations, list):
        raise ValueError("expected arrays of sessions and observations")
    evidence: dict[ClockSession, SuspendBounds] = {}
    for row in observations:
        r = _fields(row, "session service_start_ns service_stop_ns outer inner")
        s = _session(r["session"])
        if s in evidence:
            raise ValueError("duplicate observation for clock session")
        evidence[s] = service_bounds(
            ServiceWindow(s, _integer(r["service_start_ns"]), _integer(r["service_stop_ns"])),
            outer=_pair(r["outer"]),
            inner=_pair(r["inner"]),
        )
    expected = tuple(_session(row) for row in roster)
    overall, statuses = combine_hosts(expected, evidence, _integer(root["allowed_suspend_ns"]))
    return {
        "kind": "local_suspend_diagnostic_only",
        "status": overall,
        "hosts": [
            {
                "session": asdict(session),
                "status": statuses[session.host],
                "in_service_ns": asdict(evidence[session]) if session in evidence else None,
            }
            for session in expected
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        report = replay(load_json(args.input))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
