"""Offline replay for normalized, separately witnessed PAUSE snapshots."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_pause import (
    CountEvidence,
    Direction,
    Snapshot,
    Stream,
    Witness,
    count_window,
    observation,
    peer_reports,
)
from oma.pilot_replay_suite import load_json


def _fields(value: object, names: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(names.split()):
        raise ValueError("expected fields: " + names)
    return value


def _label(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected a text identifier or evidence note")
    return value


def _pair(value: object) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected an integer pair")
    a, b = value
    if type(a) is not int or type(b) is not int:
        raise ValueError("expected an integer pair")
    return a, b


def _report(window: MeterInterval, trial: str, value: object) -> tuple[Stream, CountEvidence]:
    row = _fields(value, "port peer direction epoch continuous evidence snapshots")
    direction = row["direction"]
    mode: Direction
    if direction == "tx":
        mode = "tx"
    elif direction == "rx":
        mode = "rx"
    else:
        raise ValueError("expected tx or rx")
    state = row["continuous"]
    if type(state) is not bool:
        raise ValueError("continuity must be explicitly boolean")
    stream = Stream(trial, _label(row["port"]), _label(row["peer"]), mode, _label(row["epoch"]))
    witness = Witness(stream, state, _label(row["evidence"]))
    raw = row["snapshots"]
    if not isinstance(raw, list):
        raise ValueError("snapshots must be an array")
    snapshots = []
    for item in raw:
        data = _fields(item, "time_us count")
        value = data["count"]
        if value is not None and type(value) is not int:
            raise ValueError("expected integer or null counter")
        snapshots.append(Snapshot(stream, Bounds(*_pair(data["time_us"])), value))
    return stream, count_window(window, witness, tuple(snapshots))


def replay(value: object) -> dict[str, object]:
    root = _fields(value, "trial accepted_us transmitter receiver")
    window = MeterInterval(*_pair(root["accepted_us"]))
    trial = _label(root["trial"])
    tx_id, tx = _report(window, trial, root["transmitter"])
    rx_id, rx = _report(window, trial, root["receiver"])
    pair = peer_reports(tx_id, tx, rx_id, rx)
    return {
        "kind": "hop_local_counter_diagnostic",
        "transmit": {"port": tx_id.port, **asdict(pair.transmit), "status": observation(tx)},
        "receive": {"port": rx_id.port, **asdict(pair.receive), "status": observation(rx)},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        report = replay(load_json(args.input))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
