"""Small OMA1 IPv4 loopback contract rehearsal, not an Ethernet test."""

import argparse
import csv
import io
import json
import socket
import sys
from pathlib import Path
from time import monotonic_ns

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import (
    MAX_DATAGRAM,
    MAX_USEFUL_OCTETS,
    PilotFrame,
    inspect_frame,
    local_duplex_payload,
)
from oma.pilot_receipt_bundle import RawObservation, ReceiptScope, replay_bundle, write_bundle
from oma.pilot_receipt_writer import Boundary, RecorderReport

CAPTURE = "target-b-ipv4-loopback"
EPOCH = "local-read-call"
HOST = "127.0.0.1"
SIZE = MAX_USEFUL_OCTETS
ROSTER = (
    ("forward", ReceiptScope(CAPTURE, "forward", EPOCH, 101, 2), (0, 1)),
    ("reverse", ReceiptScope(CAPTURE, "reverse", EPOCH, 102, 2), (0, 1)),
    ("stale", ReceiptScope(CAPTURE + "-stale-probe", "forward", EPOCH, 99, 1), (0,)),
    ("truncated", ReceiptScope(CAPTURE + "-truncated-probe", "forward", EPOCH, 101, 1), ()),
)


def _validate_pair(receiver: socket.socket, sender: socket.socket) -> None:
    if (
        receiver.family != socket.AF_INET
        or receiver.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_DGRAM
        or receiver.getsockname()[0] != HOST
        or sender.getsockname()[0] != HOST
        or receiver.getpeername() != sender.getsockname()
        or sender.getpeername() != receiver.getsockname()
    ):
        raise ValueError("expected mutually connected IPv4 loopback datagram endpoints")


def _receive(receiver: socket.socket, sender: socket.socket, limit: int) -> RawObservation:
    _validate_pair(receiver, sender)
    before = monotonic_ns()
    data, control, flags, peer = receiver.recvmsg(limit, 0)
    after = monotonic_ns()
    # Connected UDP filters peers; when recvmsg reports an address, also
    # check it. Timestamps bracket the read, not network arrival.
    if peer is not None and peer != sender.getsockname():
        raise ValueError("unexpected loopback datagram peer")
    boundary: Boundary = "one_datagram"
    if flags & socket.MSG_TRUNC:
        boundary = "truncated"
    elif flags or control:
        boundary = "unresolved"
    return RawObservation(TimeBounds(before // 1000, (after + 999) // 1000), data, boundary)


def _exchange(
    sender: socket.socket, receiver: socket.socket, stream: int, seq: int, limit: int
) -> RawObservation:
    raw = PilotFrame(stream, seq, local_duplex_payload(stream, seq, SIZE)).encode()
    if sender.send(raw) != len(raw):
        raise ValueError("short localhost UDP send")
    return _receive(receiver, sender, limit)


def run(directory: Path) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("Linux required for this recvmsg rehearsal")
    directory.mkdir()
    with (
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as a,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as b,
    ):
        for sock in (a, b):
            sock.bind((HOST, 0))  # Ephemeral ports; only loopback.
            sock.settimeout(1)
        a.connect(b.getsockname())
        b.connect(a.getsockname())
        for name, scope, sequences in ROSTER:
            tx, rx = (b, a) if scope.direction == "reverse" else (a, b)
            if name == "truncated":
                observations = [_exchange(tx, rx, scope.stream_id, 2, MAX_DATAGRAM - 4)]
                if observations[0].boundary != "truncated":
                    raise ValueError("short receive did not expose MSG_TRUNC")
            else:
                observations = [
                    _exchange(tx, rx, scope.stream_id, seq, MAX_DATAGRAM) for seq in sequences
                ]
                if name == "stale":
                    try:
                        inspect_frame(observations[0].data, stream_id=101)
                    except ValueError as exc:
                        if "declared frame version and stream" not in str(exc):
                            raise
                    else:
                        raise ValueError("stale stream unexpectedly accepted")
            write_bundle(directory / name, scope, observations)
    return replay(directory)


def replay(directory: Path) -> dict[str, object]:
    """Verify closed file bytes/reports against the fixed roster; no sockets."""
    result: dict[str, object] = {}
    for name, scope, sequences in ROSTER:
        bundle = replay_bundle(directory / name, local_duplex_payload_octets=SIZE)
        truncated = name == "truncated"
        rows = list(csv.DictReader(io.StringIO(bundle.csv)))
        expected_report = RecorderReport(
            max(1, len(sequences)), len(sequences), int(truncated), 0, 0, 0, 0, "flushed"
        )
        if (
            bundle.scope != scope
            or bundle.writer != expected_report
            or [int(row["seq"]) for row in rows] != list(sequences)
            or any(row["integrity"] != "pass" or int(row["useful_octets"]) != SIZE for row in rows)
        ):
            raise ValueError(f"bundle differs from frozen loopback roster: {name}")
        result[name] = {
            "exact_retained_records": len(rows),
            "truncated": bundle.writer.truncated,
            # Old stream is preserved under its own scope, never counted
            # as a receipt for the admitted forward stream.
            "current_stream_useful_octets": (
                len(rows) * SIZE if name in ("forward", "reverse") else 0
            ),
            "stale_stream_excluded": name == "stale",
        }
    return {
        "classification": "ipv4_loopback_software_only",
        "observations": result,
        "capture_complete": False,
        "service_qualified": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    try:
        result = replay(args.directory) if args.replay else run(args.directory)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
