"""Audit a raw file in one pass, without materializing a normalized CSV."""

import argparse
import csv
import json
from pathlib import Path

from oma.meter_coverage import MeterInterval
from oma.pilot_frame import MAX_USEFUL_OCTETS
from oma.pilot_frame_io import iter_raw_receipts
from oma.receiver_evidence import ReceiverPlan, SequenceSpan
from oma.receiver_window_bitmap import bitmap_delivery_bounds


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    for name in ("capture", "direction", "epoch"):
        parser.add_argument(f"--{name}", required=True)
    for name in (
        "stream-id",
        "max-rows",
        "first-seq",
        "end-seq",
        "useful-octets",
        "start-us",
        "end-us",
        "bitmap-budget-bytes",
    ):
        parser.add_argument(f"--{name}", type=int, required=True)
    parser.add_argument(
        "--local-duplex",
        action="store_true",
        help="require the predeclared deterministic local payload in addition to CRC",
    )
    args = parser.parse_args()
    try:
        window = MeterInterval(args.start_us, args.end_us)
        plan = ReceiverPlan(SequenceSpan(args.first_seq, args.end_seq), args.useful_octets)
        if plan.expected.end > 2**64 or plan.useful_octets_per_packet > MAX_USEFUL_OCTETS:
            raise ValueError("plan exceeds the OMA1 frame bounds")
        with args.csv.open(encoding="utf-8", newline="") as source:
            timed = iter_raw_receipts(
                source,
                capture=args.capture,
                direction=args.direction,
                epoch=args.epoch,
                stream_id=args.stream_id,
                max_rows=args.max_rows,
                local_duplex_payload_octets=args.useful_octets if args.local_duplex else None,
            )
            report = bitmap_delivery_bounds(
                plan,
                window,
                timed,
                capture_complete=False,
                bitmap_budget_bytes=args.bitmap_budget_bytes,
            )
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "classification": "raw_file_offline_unbound",
                "capture": args.capture,
                "direction": args.direction,
                "epoch": args.epoch,
                "stream_id": args.stream_id,
                "window_us": [window.start_us, window.end_us],
                "sequence_span": [plan.expected.start, plan.expected.end],
                "useful_octets_per_packet": plan.useful_octets_per_packet,
                "integrity_profile": "local_duplex_exact" if args.local_duplex else "crc_only",
                "unique_payload_bits": [report.useful_bits.lo, report.useful_bits.hi],
                "inside_records": report.inside_records,
                "edge_uncertain_records": report.edge_uncertain_records,
                "outside_records": report.outside_records,
                "capture_complete": False,
                "service_qualified": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
