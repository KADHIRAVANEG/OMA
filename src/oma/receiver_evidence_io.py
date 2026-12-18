"""Replay sender ranges and normalized receiver receipts without sending packets."""

import argparse
import csv
import hashlib
import io
import json
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from oma.receiver_evidence import (
    Receipt,
    ReceiverPlan,
    SequenceSpan,
    assess_delivery,
    qualify_delivery,
    verify_sender_ranges,
)


def _rows(source: TextIO, header: list[str]) -> list[list[str]]:
    rows = csv.reader(source, strict=True)
    if next(rows, None) != header:
        raise ValueError("expected CSV header " + ",".join(header))
    result = []
    for line, row in enumerate(rows, start=2):
        if len(row) != len(header):
            raise ValueError(f"wrong field count at CSV row {line}")
        result.append(row)
    return result


def read_receipts(source: TextIO) -> tuple[Receipt, ...]:
    result = []
    for seq, size, integrity in _rows(source, ["seq", "useful_octets", "integrity"]):
        if integrity not in ("pass", "fail"):
            raise ValueError("integrity must be pass or fail")
        result.append(Receipt(int(seq), int(size), integrity == "pass"))
    return tuple(result)


def read_sender(source: TextIO) -> tuple[SequenceSpan, ...]:
    return tuple(
        SequenceSpan(int(start), int(end))
        for start, end in _rows(source, ["start_sequence", "end_sequence_exclusive"])
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sender_csv", type=Path)
    parser.add_argument("receiver_csv", type=Path)
    parser.add_argument("--start-sequence", type=int, required=True)
    parser.add_argument("--end-sequence", type=int, required=True, help="exclusive")
    parser.add_argument("--useful-octets", type=int, required=True)
    parser.add_argument("--max-missing", type=int, required=True)
    parser.add_argument("--max-missing-run", type=int, required=True)
    parser.add_argument("--complete-receiver-capture", action="store_true")
    parser.add_argument(
        "--receiver-summary", action="store_true", help="emit normalized join input"
    )
    parser.add_argument("--external-service-verified", action="store_true")
    args = parser.parse_args(argv)
    if args.external_service_verified and not args.receiver_summary:
        parser.error("--external-service-verified is only valid with --receiver-summary")
    try:
        sender_raw = args.sender_csv.read_bytes()
        receiver_raw = args.receiver_csv.read_bytes()
        plan = ReceiverPlan(
            SequenceSpan(args.start_sequence, args.end_sequence), args.useful_octets
        )
        sender = read_sender(io.StringIO(sender_raw.decode("utf-8"), newline=""))
        receipts = read_receipts(io.StringIO(receiver_raw.decode("utf-8"), newline=""))
        verify_sender_ranges(plan, sender)
        evidence = assess_delivery(plan, receipts, capture_complete=args.complete_receiver_capture)
        check = qualify_delivery(
            evidence, max_missing=args.max_missing, max_missing_run=args.max_missing_run
        )
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    if args.receiver_summary:
        print(
            json.dumps(
                {
                    "unique_payload_bits_lo": evidence.useful_bits.lo,
                    "unique_payload_bits_hi": evidence.useful_bits.hi,
                    "service_qualified": check.outcome == "pass" and args.external_service_verified,
                },
                sort_keys=True,
            )
        )
        return 0
    print(
        json.dumps(
            {
                "schema": 1,
                "sender_sha256": hashlib.sha256(sender_raw).hexdigest(),
                "receiver_sha256": hashlib.sha256(receiver_raw).hexdigest(),
                "plan": asdict(plan),
                "delivery_evidence": asdict(evidence),
                "sequence_service": asdict(check),
                "max_missing": args.max_missing,
                "max_missing_run": args.max_missing_run,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
