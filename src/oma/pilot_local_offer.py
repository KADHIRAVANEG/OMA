"""Join two Linux-local shakedown paths without IP traffic or bench hardware."""

import argparse
import csv
import json
import socket
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from oma.pilot_frame import PilotFrame
from oma.pilot_receipt_bundle import ReceiptScope, replay_bundle, write_bundle
from oma.pilot_receipt_local import read_local_observation
from oma.receiver_evidence import SequenceSpan
from oma.sender_offer import audit_sender_offer
from oma.sender_offer_io import SENDER_LEDGER_COLUMNS, read_attempts

Case = Literal["exact", "wrong-size"]


def run(directory: Path, case: Case) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("the local shakedown requires Linux")
    if case not in ("exact", "wrong-size"):
        raise ValueError("unknown local control case")
    scope = ReceiptScope(f"local-offer-{case}", "forward", "local-monotonic", 17, 4)
    sequence = SequenceSpan(100, 102)
    rows = []
    tx, rx = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    with tx, rx:
        rx.setblocking(False)
        for index in range(sequence.start, sequence.end):
            payload = b"testx" if case == "wrong-size" and index == 101 else b"test"
            data = PilotFrame(scope.stream_id, index, payload).encode()
            written = tx.send(data)
            rows.append(
                (
                    scope.capture,
                    scope.direction,
                    scope.stream_id,
                    index,
                    len(data),
                    "returned",
                    written,
                )
            )
        observations = (read_local_observation(rx), read_local_observation(rx))
    write_bundle(directory, scope, observations)
    path = directory / "sender-attempts.csv"
    with path.open("x", encoding="utf-8", newline="") as dst:
        writer = csv.writer(dst, lineterminator="\n")
        writer.writerow(SENDER_LEDGER_COLUMNS)
        writer.writerows(rows)
    with path.open(encoding="utf-8", newline="") as src:
        ledger = read_attempts(
            src, capture=scope.capture, direction=scope.direction, stream_id=scope.stream_id
        )
    offer = audit_sender_offer(sequence, 4, ledger)
    receipt = replay_bundle(directory)
    if receipt.scope != scope or receipt.writer.written != 2:
        raise ValueError("local receipt result differs from the intended two-frame control")
    size_faults = (101,) if case == "wrong-size" else ()
    if offer.wrong_datagram_size != size_faults or offer.accepted_at_application != 2 - len(
        size_faults
    ):
        raise ValueError("local offer result differs from the intended size control")
    return {
        "classification": "linux_local_software_only",
        "scope": asdict(scope),
        "expected_useful_octets": 4,
        "offer": asdict(offer),
        "writer": asdict(receipt.writer),
        "sender_ranges_available": bool(offer.usable_sender_ranges),
        "service_qualified": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_bundle_directory", type=Path)
    parser.add_argument("--case", choices=("exact", "wrong-size"), required=True)
    args = parser.parse_args()
    try:
        output = run(args.new_bundle_directory, args.case)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
