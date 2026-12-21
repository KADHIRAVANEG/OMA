"""Create a Linux-local receipt shakedown bundle without IP traffic or hardware."""

import argparse
import json
import socket
import sys
from dataclasses import asdict
from pathlib import Path

from oma.pilot_frame import MAX_USEFUL_OCTETS, PilotFrame
from oma.pilot_receipt_bundle import ReceiptScope, write_bundle
from oma.pilot_receipt_local import read_local_observation

SCOPE = ReceiptScope("local-shakedown", "forward", "local-monotonic", 7, 4)


def run(directory: Path) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("the local shakedown requires Linux")
    tx, rx = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    with tx, rx:
        rx.setblocking(False)
        raw = PilotFrame(7, 100, bytes(MAX_USEFUL_OCTETS)).encode()
        tx.send(raw)
        tx.send(raw + b"x")
        observations = (read_local_observation(rx), read_local_observation(rx))
    report = write_bundle(directory, SCOPE, observations)
    if (report.observed, report.written, report.truncated) != (2, 1, 1):
        raise ValueError("local receive boundary did not match the two-message control")
    return {
        "classification": "linux_local_software_only",
        "scope": asdict(SCOPE),
        "writer": asdict(report),
        "capture_complete": False,
        "service_qualified": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_bundle_directory", type=Path)
    args = parser.parse_args()
    try:
        output = run(args.new_bundle_directory)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
