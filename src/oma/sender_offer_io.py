"""Replay a bounded application sender ledger without sending traffic."""

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal, TextIO, cast

from oma.receiver_evidence import SequenceSpan
from oma.sender_offer import SendAttempt, audit_sender_offer

SENDER_ATTEMPT_LIMIT = 100_000

SENDER_LEDGER_COLUMNS = [
    "capture",
    "direction",
    "stream_id",
    "sequence",
    "submitted_octets",
    "outcome",
    "returned_octets",
]


def read_attempts(
    source: TextIO, *, capture: str, direction: str, stream_id: int
) -> tuple[SendAttempt, ...]:
    if (
        not capture
        or capture != capture.strip()
        or not capture.isprintable()
        or direction not in ("forward", "reverse")
        or type(stream_id) is not int
        or not 0 <= stream_id < 2**64
    ):
        raise ValueError("explicit capture, direction and stream ID required")
    scope = [capture, direction, str(stream_id)]
    reader = csv.reader(source, strict=True)
    if next(reader, None) != SENDER_LEDGER_COLUMNS:
        raise ValueError("expected sender offer ledger header")
    attempts: list[SendAttempt] = []
    for index, row in enumerate(reader, start=1):
        if index > SENDER_ATTEMPT_LIMIT:
            raise ValueError("sender ledger exceeds the shakedown row limit")
        if len(row) != len(SENDER_LEDGER_COLUMNS) or row[:3] != scope:
            raise ValueError(f"attempt row {index} does not match the independent sender scope")
        sequence, submitted, outcome, returned = row[3:]
        if outcome not in ("returned", "error", "unknown"):
            raise ValueError(f"attempt row {index} needs an explicit outcome")
        attempts.append(
            SendAttempt(
                int(sequence),
                int(submitted),
                cast(Literal["returned", "error", "unknown"], outcome),
                int(returned) if returned else None,
            )
        )
    return tuple(attempts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--capture", required=True)
    parser.add_argument("--direction", choices=("forward", "reverse"), required=True)
    for name in ("stream-id", "first-seq", "end-seq", "useful-octets"):
        parser.add_argument(f"--{name}", type=int, required=True)
    parser.add_argument("--sender-csv", action="store_true")
    args = parser.parse_args()
    try:
        expected = SequenceSpan(args.first_seq, args.end_seq)
        with args.ledger.open(encoding="utf-8", newline="") as source:
            attempts = read_attempts(
                source, capture=args.capture, direction=args.direction, stream_id=args.stream_id
            )
        result = audit_sender_offer(expected, args.useful_octets, attempts)
        if args.sender_csv:
            if not result.usable_sender_ranges:
                raise ValueError("planned offer not fully accounted for; inspect the JSON report")
            print("start_sequence,end_sequence_exclusive")
            print(f"{expected.start},{expected.end}")
            return
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "classification": "application_offer_only",
                "capture": args.capture,
                "direction": args.direction,
                "stream_id": args.stream_id,
                "expected": asdict(expected),
                "offer": asdict(result),
                "service_qualified": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
