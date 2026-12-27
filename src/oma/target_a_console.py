"""Strict byte-integrity checks for revised Target A ASCII console records."""

import argparse
import json
from binascii import crc_hqx
from pathlib import Path
from typing import BinaryIO

MAX_RECORD_BYTES = 348
UINT32_MAX = (1 << 32) - 1
PAYLOAD_BITS = 512
_FRAME_BIT_MODULUS = (UINT32_MAX + 1) * PAYLOAD_BITS
_RECEIVER_COUNTERS = (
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
)
_MONOTONE_COUNTERS = (*_RECEIVER_COUNTERS, "txseq", "diagfault", "resetrefused")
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


def check_measurement_window(source: BinaryIO, max_report_gap_ms: int) -> dict[str, int]:
    """Audit necessary relations in a bounded, nonwrapping single-epoch window.

    The caller must establish endpoint identity, no resets/wraps and actual
    bounded elapsed time independently. Local ms is not calibrated time, and
    txseq counts queued frames rather than completed physical transmissions.
    """
    if type(max_report_gap_ms) is not int or not 1000 <= max_report_gap_ms < (1 << 31):
        raise ValueError("maximum report gap must be an integer in [1000, 2^31) ms")
    first: dict[str, int] | None = None
    previous: dict[str, int] | None = None
    count = 0
    while raw := source.readline(MAX_RECORD_BYTES + 1):
        current = verify_record(raw)
        if previous is None:
            first = current
        else:
            if current["report"] != previous["report"] + 1:
                raise ValueError("nonconsecutive or wrapping report attempts in measurement window")
            if current["epoch"] != previous["epoch"]:
                raise ValueError("receiver epoch changed in measurement window")
            elapsed = current["ms"] - previous["ms"]
            if not 1000 <= elapsed <= max_report_gap_ms:
                raise ValueError("local report gap is outside the declared measurement window")
            delta = {name: current[name] - previous[name] for name in _MONOTONE_COUNTERS}
            if min(delta.values()) < 0:
                raise ValueError("counter decreased or wrapped in measurement window")
            if delta["bits"] != PAYLOAD_BITS * delta["frames"]:
                raise ValueError("compared payload increment does not equal candidate frames")
            if delta["errors"] > delta["bits"]:
                raise ValueError("payload mismatch increment exceeds compared bits")
            if delta["good"] + delta["reorder"] + delta["crc"] > delta["frames"]:
                raise ValueError("disjoint frame outcome increments exceed candidate frames")
            # Both qualified outcomes require exactly zero payload mismatches.
            # Every CRC-good unqualified candidate has at least one mismatch;
            # CRC-bad candidates can have zero (e.g. only the CRC bytes differ).
            unqualified = delta["frames"] - delta["good"] - delta["reorder"]
            minimum_errors = unqualified - delta["crc"]
            if not minimum_errors <= delta["errors"] <= PAYLOAD_BITS * unqualified:
                raise ValueError("payload mismatch increment contradicts frame outcomes")
            # The firmware advances the expected sequence only on a
            # payload-qualified in-order/ahead candidate. The unsigned
            # forward delta must be strictly below the uint32 half range.
            if delta["gaps"] > ((1 << 31) - 1) * delta["good"]:
                raise ValueError("sequence gap increment contradicts qualified forward frames")
        # Both counters are reset together and incremented once per candidate.
        # One full uint32 frame-counter cycle advances uint64 bits by 2^41.
        # That modulus also divides 2^64, so older overflow cannot break
        # this necessary relation, even though the selected window refuses wraps.
        if current["bits"] % _FRAME_BIT_MODULUS != current["frames"] * PAYLOAD_BITS:
            raise ValueError("absolute compared payload count contradicts candidate frames")
        previous = current
        count += 1
    if first is None or previous is None or count < 2:
        raise ValueError("measurement window requires at least two records")
    return {
        "records": count,
        "first_report": first["report"],
        "last_report": previous["report"],
        "receiver_epoch": first["epoch"],
        "elapsed_local_ms": previous["ms"] - first["ms"],
        **{f"delta_{name}": previous[name] - first[name] for name in _MONOTONE_COUNTERS},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument(
        "--max-report-gap-ms",
        type=int,
        help="also check necessary no-wrap, single-epoch measurement counter relations",
    )
    args = parser.parse_args(argv)
    try:
        with args.capture.open("rb") as source:
            result = (
                check_capture(source)
                if args.max_report_gap_ms is None
                else check_measurement_window(source, args.max_report_gap_ms)
            )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({**result, "physical_validation": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
