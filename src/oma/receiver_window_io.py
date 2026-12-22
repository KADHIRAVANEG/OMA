"""Audit timestamped receipt rows against a pilot window without sending packets."""

import argparse
import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

from oma.meter_coverage import MeterInterval
from oma.pilot_deadline import TimeBounds
from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan
from oma.receiver_window import TimedReceipt, delivery_bounds
from oma.receiver_window_bitmap import bitmap_delivery_bounds

_COLUMNS = [
    "capture",
    "direction",
    "epoch",
    "arrival_lo_us",
    "arrival_hi_us",
    "seq",
    "useful_octets",
    "integrity",
]


def iter_receipts(
    source: TextIO, *, capture: str, direction: str, epoch: str
) -> Iterator[TimedReceipt]:
    expected = [capture, direction, epoch]
    if direction not in ("forward", "reverse") or any(
        not value or value != value.strip() for value in expected
    ):
        raise ValueError("capture, ordered direction and clock epoch must be explicit")
    rows = csv.reader(source, strict=True)
    if next(rows, None) != _COLUMNS:
        raise ValueError("expected timestamped receipt header")
    for index, row in enumerate(rows, start=2):
        if len(row) != len(_COLUMNS) or row[:3] != expected:
            raise ValueError(f"receipt row {index} does not match the frozen capture scope")
        low, high, seq, octets, integrity = row[3:]
        if integrity not in ("pass", "fail"):
            raise ValueError(f"receipt row {index} needs explicit integrity")
        yield TimedReceipt(
            TimeBounds(int(low), int(high)), Receipt(int(seq), int(octets), integrity == "pass")
        )


def read_receipts(
    source: TextIO, *, capture: str, direction: str, epoch: str
) -> tuple[TimedReceipt, ...]:
    return tuple(iter_receipts(source, capture=capture, direction=direction, epoch=epoch))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    for name in ("capture", "direction", "epoch"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("start-us", "end-us", "first-seq", "end-seq", "useful-octets"):
        parser.add_argument(f"--{name}", type=int, required=True)
    parser.add_argument("--complete-capture", action="store_true")
    parser.add_argument("--bitmap-budget-bytes", type=int, help="stream normalized records")
    args = parser.parse_args()
    try:
        window = MeterInterval(args.start_us, args.end_us)
        plan = ReceiverPlan(SequenceSpan(args.first_seq, args.end_seq), args.useful_octets)
        with args.csv.open(encoding="utf-8", newline="") as source:
            rows = iter_receipts(
                source, capture=args.capture, direction=args.direction, epoch=args.epoch
            )
            if args.bitmap_budget_bytes is None:
                report = delivery_bounds(
                    plan, window, tuple(rows), capture_complete=args.complete_capture
                )
            else:
                report = bitmap_delivery_bounds(
                    plan,
                    window,
                    rows,
                    capture_complete=args.complete_capture,
                    bitmap_budget_bytes=args.bitmap_budget_bytes,
                )
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "capture": args.capture,
                "direction": args.direction,
                "epoch": args.epoch,
                "window_us": [window.start_us, window.end_us],
                "unique_payload_bits": [report.useful_bits.lo, report.useful_bits.hi],
                "inside_records": report.inside_records,
                "edge_uncertain_records": report.edge_uncertain_records,
                "outside_records": report.outside_records,
                "capture_complete": report.capture_complete,
                "service_qualified": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
