"""Spool finite local duplex receipts during acquisition; never opens an IP path."""

import argparse
import csv
import json
import socket
import sys
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import file_digest
from os import fstat
from pathlib import Path

from oma.pilot_frame import MAX_USEFUL_OCTETS, PilotFrame, local_duplex_payload
from oma.pilot_receipt_local import read_local_observation
from oma.pilot_receipt_writer import RawReceiptWriter
from oma.sender_offer_io import SENDER_LEDGER_COLUMNS

MAX_FRAMES = 16_384
CAPTURE = "local-stream"
EPOCH = "local-monotonic"
DIRECTIONS = ("forward", "reverse")
STREAMS = (17, 18)
REPORT = "local-acquisition.json"


def _file_record(path: Path) -> dict[str, object]:
    with path.open("rb") as source:
        size = fstat(source.fileno()).st_size
        digest = file_digest(source, "sha256").hexdigest()
    return {"name": path.name, "size_bytes": size, "sha256": digest}


def run(directory: Path, count: int, size: int) -> dict[str, object]:
    if sys.platform != "linux":
        raise ValueError("local acquisition requires Linux")
    if type(count) is not int or not 1 <= count <= MAX_FRAMES:
        raise ValueError("count outside finite local acquisition cap")
    if type(size) is not int or not 1 <= size <= MAX_USEFUL_OCTETS:
        raise ValueError("payload size outside frame bounds")
    directory.mkdir()
    roots = tuple(directory / direction for direction in DIRECTIONS)
    for root in roots:
        root.mkdir()
    limits: list[tuple[int, int] | None] = [None, None]
    with ExitStack() as stack:
        receipts = [
            RawReceiptWriter(
                stack.enter_context(
                    (root / "raw-receipts.csv").open("x", newline="", encoding="utf-8")
                ),
                capture=CAPTURE,
                direction=direction,
                epoch=EPOCH,
                max_rows=count,
            )
            for direction, root in zip(DIRECTIONS, roots, strict=True)
        ]
        senders = [
            csv.writer(
                stack.enter_context(
                    (root / "sender-attempts.csv").open("x", newline="", encoding="utf-8")
                ),
                lineterminator="\n",
            )
            for root in roots
        ]
        for sender in senders:
            sender.writerow(SENDER_LEDGER_COLUMNS)
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
        stack.enter_context(left)
        stack.enter_context(right)
        left.setblocking(False)
        right.setblocking(False)
        for sequence in range(count):
            for i, tx in enumerate((left, right)):
                stream = STREAMS[i]
                raw = PilotFrame(
                    stream, sequence, local_duplex_payload(stream, sequence, size)
                ).encode()
                written = tx.send(raw)
                senders[i].writerow(
                    [
                        CAPTURE,
                        DIRECTIONS[i],
                        stream,
                        sequence,
                        len(raw),
                        "returned",
                        written,
                    ]
                )
                if written != len(raw):
                    raise OSError("local send did not return the full record")
            for i, rx in enumerate((right, left)):
                observed = read_local_observation(rx)
                receipts[i].record(observed.time, observed.data, boundary=observed.boundary)
                old = limits[i]
                limits[i] = (
                    observed.time.lo if old is None else min(old[0], observed.time.lo),
                    observed.time.hi + 1 if old is None else max(old[1], observed.time.hi + 1),
                )
        reports = [writer.flush_and_seal() for writer in receipts]
    # No complete run report can appear before all files have closed.
    if any(report.observed != count or report.written != count for report in reports):
        raise ValueError("local writer did not retain all observed records")
    directions = {
        direction: {
            "stream_id": stream,
            "writer": asdict(report),
            "read_envelope_us": envelope,
            "raw": _file_record(root / "raw-receipts.csv"),
            "sender": _file_record(root / "sender-attempts.csv"),
        }
        for root, direction, stream, report, envelope in zip(
            roots, DIRECTIONS, STREAMS, reports, limits, strict=True
        )
    }
    result = {
        "classification": "linux_local_software_only",
        "capture": CAPTURE,
        "epoch": EPOCH,
        "planned_count_per_direction": count,
        "planned_useful_octets": size,
        "directions": directions,
        "capture_complete": False,
        "service_qualified": False,
    }
    staging = directory / (REPORT + ".pending")
    staging.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    staging.rename(directory / REPORT)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--size", type=int, required=True)
    args = parser.parse_args()
    try:
        result = run(args.new_directory, args.count, args.size)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
