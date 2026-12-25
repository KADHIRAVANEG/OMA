"""Strict byte-integrity checks for revised Target A ASCII console records."""

import argparse
import json
from binascii import crc_hqx
from pathlib import Path
from typing import BinaryIO

MAX_RECORD_BYTES = 348
UINT32_MAX = (1 << 32) - 1
_FIELDS = (
    "ms",
    "frames",
    "good",
    "bits",
    "errors",
    "gaps",
    "reorder",
    "crc",
    "hdr",
    "uart",
    "overrun",
    "up",
    "epoch",
    "paused",
    "txseq",
    "rxq",
    "rxpending",
    "resetrefused",
    "diagfault",
    "report",
)


def _decimal(value: bytes, upper: int) -> int:
    if not value.isdigit() or (len(value) > 1 and value.startswith(b"0")):
        raise ValueError("expected canonical unsigned decimal")
    n = int(value)
    if n > upper:
        raise ValueError("counter out of range")
    return n


def verify_record(raw: bytes) -> dict[str, int]:
    """Check exact emitted bytes, not completeness, physical or control evidence."""
    if not isinstance(raw, bytes) or not raw.endswith(b"\n") or len(raw) > MAX_RECORD_BYTES:
        raise ValueError("expected one bounded raw LF-terminated record")
    prefix, sep, checksum = raw[:-1].rpartition(b" linecrc=")
    if not sep or len(checksum) != 4 or any(c not in b"0123456789abcdef" for c in checksum):
        raise ValueError("missing or noncanonical report CRC")
    if crc_hqx(prefix, 0xFFFF) != int(checksum, 16):
        raise ValueError("report CRC mismatch")
    tokens = prefix.split(b" ")
    if len(tokens) != len(_FIELDS):
        raise ValueError("unexpected report field count")
    output = {}
    for name, token in zip(_FIELDS, tokens, strict=True):
        key, eq, value = token.partition(b"=")
        if not eq or key != name.encode("ascii"):
            raise ValueError("unexpected report field order or name")
        if name in ("bits", "errors"):
            hi, colon, lo = value.partition(b":")
            if not colon:
                raise ValueError("expected high:low halves")
            output[name] = (_decimal(hi, UINT32_MAX) << 32) | _decimal(lo, UINT32_MAX)
        else:
            maximum = (
                1 if name in ("up", "paused", "rxpending") else 255 if name == "rxq" else UINT32_MAX
            )
            output[name] = _decimal(value, maximum)
    return output


def consecutive_reports(raw_records: tuple[bytes, ...]) -> tuple[dict[str, int], ...]:
    """Reject internal missing/repeated report ordinals, allowing uint32 wrap.

    This does not identify a boot, missing prefix/suffix or omitted whole run.
    The host must retain independent device/epoch/session and boundaries.
    """
    if not raw_records:
        raise ValueError("no records")
    records = tuple(verify_record(raw) for raw in raw_records)
    for a, b in zip(records, records[1:], strict=False):
        if ((a["report"] + 1) & UINT32_MAX) != b["report"]:
            raise ValueError("nonconsecutive report attempts")
    return records


def check_capture(source: BinaryIO) -> dict[str, int]:
    """Stream exact records from a bounded-line binary capture."""
    count = 0
    first = previous = 0
    while raw := source.readline(MAX_RECORD_BYTES + 1):
        record = verify_record(raw)
        ordinal = record["report"]
        if count:
            if ((previous + 1) & UINT32_MAX) != ordinal:
                raise ValueError("nonconsecutive report attempts")
        else:
            first = ordinal
        previous = ordinal
        count += 1
    if not count:
        raise ValueError("no records")
    return {"records": count, "first_report": first, "last_report": previous}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.capture.open("rb") as source:
            result = check_capture(source)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({**result, "physical_validation": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
