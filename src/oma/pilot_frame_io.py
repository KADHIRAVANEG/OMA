"""Normalize bounded, raw application datagram exports; no capture is started."""

import argparse
import csv
import io
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import MAX_DATAGRAM, MAX_USEFUL_OCTETS, inspect_frame
from oma.receiver_evidence import Receipt
from oma.receiver_window import TimedReceipt

RAW_COLUMNS = ["capture", "direction", "epoch", "arrival_lo_us", "arrival_hi_us", "datagram_hex"]
_OUTPUT = [*RAW_COLUMNS[:-1], "seq", "useful_octets", "integrity"]
_HEX = re.compile(r"[0-9a-fA-F]+")


def iter_raw_receipts(
    source: TextIO,
    *,
    capture: str,
    direction: str,
    epoch: str,
    stream_id: int,
    max_rows: int,
    local_duplex_payload_octets: int | None = None,
) -> Iterator[TimedReceipt]:
    """Yield validated raw rows with a declared work cap; callers must exhaust or reject."""
    scope = [capture, direction, epoch]
    if direction not in ("forward", "reverse") or any(not x or x != x.strip() for x in scope):
        raise ValueError("capture, ordered direction and clock epoch must be explicit")
    if type(max_rows) is not int or max_rows < 1:
        raise ValueError("max rows must be a positive integer")
    if type(stream_id) is not int or not 0 <= stream_id < 2**64:
        raise ValueError("stream ID must be an unsigned 64-bit integer")
    if local_duplex_payload_octets is not None and (
        type(local_duplex_payload_octets) is not int
        or not 1 <= local_duplex_payload_octets <= MAX_USEFUL_OCTETS
    ):
        raise ValueError("planned payload length is outside the pilot frame limits")
    reader = csv.reader(source, strict=True)
    if next(reader, None) != RAW_COLUMNS:
        raise ValueError("expected raw datagram export header")
    for index, row in enumerate(reader, start=1):
        if index > max_rows:
            raise ValueError("raw export exceeds the declared row limit")
        if len(row) != len(RAW_COLUMNS) or row[:3] != scope:
            raise ValueError(f"raw record {index} does not match the declared capture scope")
        low, high, wire = row[3:]
        try:
            stamp = TimeBounds(int(low), int(high))
            if len(wire) > 2 * MAX_DATAGRAM or len(wire) % 2 or not _HEX.fullmatch(wire):
                raise ValueError("datagram must be contiguous byte-pair hex")
            obs = inspect_frame(
                bytes.fromhex(wire),
                stream_id=stream_id,
                local_duplex_payload_octets=local_duplex_payload_octets,
            )
        except ValueError as exc:
            raise ValueError(f"raw record {index}: {exc}") from exc
        yield TimedReceipt(stamp, Receipt(obs.sequence, obs.useful_octets, obs.integrity_ok))


def normalize(
    source: TextIO,
    *,
    capture: str,
    direction: str,
    epoch: str,
    stream_id: int,
    max_rows: int,
    local_duplex_payload_octets: int | None = None,
) -> str:
    """Convert all rows or reject the export; preserve the small-output cap."""
    if type(max_rows) is not int or not 1 <= max_rows <= 100_000:
        raise ValueError("max rows must be between 1 and 100000")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(_OUTPUT)
    for timed in iter_raw_receipts(
        source,
        capture=capture,
        direction=direction,
        epoch=epoch,
        stream_id=stream_id,
        max_rows=max_rows,
        local_duplex_payload_octets=local_duplex_payload_octets,
    ):
        receipt = timed.receipt
        writer.writerow(
            [
                capture,
                direction,
                epoch,
                timed.arrival_us.lo,
                timed.arrival_us.hi,
                receipt.seq,
                receipt.useful_octets,
                "pass" if receipt.integrity_ok else "fail",
            ]
        )
    return output.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    for name in ("capture", "direction", "epoch"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--stream-id", required=True, type=int)
    parser.add_argument("--max-rows", required=True, type=int)
    parser.add_argument("--local-duplex-payload-octets", type=int)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8", newline="") as file:
            normalized = normalize(
                file,
                capture=args.capture,
                direction=args.direction,
                epoch=args.epoch,
                stream_id=args.stream_id,
                max_rows=args.max_rows,
                local_duplex_payload_octets=args.local_duplex_payload_octets,
            )
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    sys.stdout.write(normalized)


if __name__ == "__main__":
    main()
