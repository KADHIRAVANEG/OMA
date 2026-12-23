"""Finite bidirectional local file rehearsal; not an Ethernet load generator."""

import argparse
import csv
import json
import socket
import sys
from dataclasses import asdict
from hashlib import shake_256
from pathlib import Path
from typing import Literal

from oma.pilot_frame import MAX_USEFUL_OCTETS, PilotFrame
from oma.pilot_receipt_bundle import (
    RAW_NAME,
    RawObservation,
    ReceiptScope,
    replay_bundle,
    write_bundle,
)
from oma.pilot_receipt_local import read_local_observation
from oma.receiver_evidence import SequenceSpan
from oma.sender_offer import SendAttempt, audit_sender_offer
from oma.sender_offer_io import SENDER_LEDGER_COLUMNS, read_attempts

Case = Literal["exact", "reverse-payload-fault"]
MAX_FRAMES = 4096


def _frame(stream: int, sequence: int, size: int) -> bytes:
    payload = shake_256(f"local-duplex:{stream}:{sequence}".encode()).digest(size)
    return PilotFrame(stream, sequence, payload).encode()


def _retain(
    directory: Path,
    scope: ReceiptScope,
    observations: list[RawObservation],
    attempts: list[SendAttempt],
) -> None:
    write_bundle(directory, scope, observations)
    path = directory / "sender-attempts.csv"
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(SENDER_LEDGER_COLUMNS)
        writer.writerows(
            (
                scope.capture,
                scope.direction,
                scope.stream_id,
                a.sequence,
                a.submitted_octets,
                a.outcome,
                a.returned_octets,
            )
            for a in attempts
        )


def _reconcile(directory: Path, scope: ReceiptScope, count: int, size: int) -> dict[str, object]:
    with (directory / "sender-attempts.csv").open(encoding="utf-8", newline="") as file:
        ledger = read_attempts(
            file, capture=scope.capture, direction=scope.direction, stream_id=scope.stream_id
        )
    offer = audit_sender_offer(SequenceSpan(0, count), size, ledger)
    receipt = replay_bundle(directory)
    # The normalized CRC check alone cannot distinguish a wrong, CRC-valid payload.
    # Reconcile the retained sequence and entire encoded record against the plan.
    expected = {_frame(scope.stream_id, i, size) for i in range(count)}
    with (directory / RAW_NAME).open(encoding="utf-8", newline="") as file:
        raw = [bytes.fromhex(row["datagram_hex"]) for row in csv.DictReader(file)]
    actual = set(raw)
    matched = len(expected & actual)
    complete = (
        receipt.scope == scope
        and receipt.writer.written == receipt.writer.observed == count
        and len(raw) == matched == count
        and bool(offer.usable_sender_ranges)
    )
    return {
        "scope": asdict(scope),
        "sender": asdict(offer),
        "writer": asdict(receipt.writer),
        "exact_unique_records": matched,
        "exact_useful_octets": matched * size,
        "local_record_match": complete,
    }


def _scopes(count: int, size: int, case: Case) -> tuple[ReceiptScope, ReceiptScope]:
    if type(count) is not int or not 1 <= count <= MAX_FRAMES:
        raise ValueError("frame count outside finite rehearsal limit")
    if type(size) is not int or not 1 <= size <= MAX_USEFUL_OCTETS:
        raise ValueError("payload size outside pilot frame limit")
    if case not in ("exact", "reverse-payload-fault"):
        raise ValueError("unknown local control case")
    capture = f"local-duplex-{case}"
    return (
        ReceiptScope(capture, "forward", "local-monotonic", 17, count),
        ReceiptScope(capture, "reverse", "local-monotonic", 18, count),
    )


def run(directory: Path, count: int, size: int, case: Case) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("local rehearsal requires Linux")
    scopes = _scopes(count, size, case)
    directory.mkdir()
    observations: tuple[list[RawObservation], list[RawObservation]] = ([], [])
    attempts: tuple[list[SendAttempt], list[SendAttempt]] = ([], [])
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    with left, right:
        left.setblocking(False)
        right.setblocking(False)
        for sequence in range(count):
            # Queue one message in each direction before draining either socket.
            # There is no IP route, pacing loop, or inferred full-load capability.
            for i, tx in enumerate((left, right)):
                scope = scopes[i]
                record = _frame(scope.stream_id, sequence, size)
                if case == "reverse-payload-fault" and i == 1 and sequence == count - 1:
                    payload = shake_256(
                        f"local-duplex:{scope.stream_id}:{sequence}".encode()
                    ).digest(size)
                    wrong = bytes([payload[0] ^ 1]) + payload[1:]
                    record = PilotFrame(scope.stream_id, sequence, wrong).encode()
                written = tx.send(record)
                attempts[i].append(SendAttempt(sequence, len(record), "returned", written))
            for i, rx in enumerate((right, left)):
                observations[i].append(read_local_observation(rx))
    for scope, obs, sent in zip(scopes, observations, attempts, strict=True):
        _retain(directory / scope.direction, scope, obs, sent)
    return replay(directory, count, size, case)


def replay(directory: Path, count: int, size: int, case: Case) -> dict[str, object]:
    """Reconcile retained artifacts with explicit local plan parameters, without sockets."""
    directions = {
        scope.direction: _reconcile(directory / scope.direction, scope, count, size)
        for scope in _scopes(count, size, case)
    }
    return {
        "classification": "linux_local_software_only",
        "planned_frames_per_direction": count,
        "planned_useful_octets_per_frame": size,
        "directions": directions,
        "local_both_match": all(row["local_record_match"] is True for row in directions.values()),
        "service_qualified": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--replay", action="store_true", help="read existing files instead")
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--case", choices=("exact", "reverse-payload-fault"), required=True)
    args = parser.parse_args()
    try:
        operation = replay if args.replay else run
        result = operation(args.directory, args.count, args.size, args.case)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
