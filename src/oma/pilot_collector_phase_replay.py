"""Replay the bounded optional collector diagnostic against raw read evidence."""

import csv
import io
from hashlib import sha256
from pathlib import Path
from typing import cast

from oma.pilot_collector_phases import (
    COLUMNS,
    MAX_EVENTS,
    TRACE_NAME,
    TRACE_REPORT,
    Event,
    Phase,
    summarize_interval,
)
from oma.pilot_deadline import TimeBounds
from oma.strict_json import decode_json

REPORT_CAP = 16_384
FILE_CAP = 10_000_000


def _read(path: Path, limit: int) -> bytes:
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("phase diagnostic exceeds replay cap")
    return data


def _integer(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("phase manifest requires nonnegative integers")
    return value


def _decimal(value: str) -> int:
    if not value.isascii() or not value.isdecimal() or len(value) > 24:
        raise ValueError("noncanonical phase stamp")
    parsed = int(value)
    if str(parsed) != value:
        raise ValueError("noncanonical phase stamp")
    return parsed


def _events(data: bytes, *, retained: int) -> tuple[Event, ...]:
    reader = csv.reader(io.StringIO(data.decode("utf-8")), strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("invalid phase trace header")
    rows: list[Event] = []
    for row in reader:
        if len(rows) >= retained or len(row) != len(COLUMNS):
            raise ValueError("phase row count or fields contradict manifest")
        phase, direction, before, after, cpu = row
        rows.append(
            Event(
                cast(Phase, phase),
                direction,
                _decimal(before),
                _decimal(after),
                None if not cpu else _decimal(cpu),
            )
        )
    if len(rows) != retained:
        raise ValueError("phase trace row count contradicts manifest")
    return tuple(rows)


def _bind_reads(
    events: tuple[Event, ...],
    reads: dict[str, list[TimeBounds]],
    *,
    collector_start_us: int,
    collector_end_us: int,
    complete: bool,
) -> None:
    positions = dict.fromkeys(reads, 0)
    previous = collector_start_us * 1000
    pending: str | None = None
    expected_direction = "forward"
    empty_pass = True
    need_sleep = False
    for event in events:
        if event.before_ns < previous or event.after_ns > collector_end_us * 1000:
            raise ValueError("phase trace outside serial collector interval")
        previous = event.after_ns
        if pending is not None:
            if event.phase != "record" or event.direction != pending:
                raise ValueError("missing matching record phase")
            pending = None
            continue
        if event.phase == "record":
            raise ValueError("record phase without successful read")
        if event.phase == "sleep":
            if not need_sleep:
                raise ValueError("sleep phase without full empty pass")
            need_sleep = False
            continue
        if need_sleep or event.direction != expected_direction:
            raise ValueError("phase order contradicts collector poll loop")
        if event.phase == "read":
            empty_pass = False
        if expected_direction == "forward":
            expected_direction = "reverse"
        else:
            expected_direction = "forward"
            need_sleep = empty_pass
            empty_pass = True
        if event.phase == "read":
            direction = event.direction
            index = positions[direction]
            if index >= len(reads[direction]):
                raise ValueError("phase read has no raw receipt")
            inner = reads[direction][index]
            # Inner bounds are floor/ceil microseconds, not exact stamps.
            # The outer ns wrapper must admit samples with those bounds.
            if event.before_ns > inner.lo * 1000 + 999 or event.after_ns < inner.hi * 1000 - 999:
                raise ValueError("phase read contradicts raw receipt timing")
            positions[direction] += 1
            pending = direction
    if complete and (pending is not None or any(positions[d] != len(reads[d]) for d in reads)):
        raise ValueError("complete phase trace missing raw read/record witnesses")
    if complete and (not need_sleep or expected_direction != "forward"):
        raise ValueError("complete phase trace missing final empty drain pass")


def replay_phase_trace(
    directory: Path,
    reads: dict[str, list[TimeBounds]],
    *,
    collector_start_us: int,
    collector_end_us: int,
    gap: TimeBounds | None,
) -> dict[str, object]:
    """Bind exact sidecar bytes to already validated raw receipt envelopes."""
    manifest = decode_json(_read(directory / TRACE_REPORT, REPORT_CAP))
    if not isinstance(manifest, dict) or set(manifest) != {
        "classification",
        "trace_complete",
        "capacity",
        "events",
        "retained",
        "discarded",
        "file",
        "capture_complete",
        "service_qualified",
    }:
        raise ValueError("invalid phase diagnostic manifest")
    if (
        manifest["classification"] != "local_collector_phase_diagnostic_only"
        or manifest["capture_complete"] is not False
        or manifest["service_qualified"] is not False
    ):
        raise ValueError("invalid phase diagnostic scope")
    cap, count, retained, discarded = (
        _integer(manifest[k]) for k in ("capacity", "events", "retained", "discarded")
    )
    complete = discarded == 0
    if (
        not 1 <= cap <= MAX_EVENTS
        or retained != min(cap, count)
        or discarded != count - retained
        or manifest["trace_complete"] is not complete
    ):
        raise ValueError("phase trace capacity or completeness contradiction")
    data = _read(directory / TRACE_NAME, FILE_CAP)
    file = manifest["file"]
    if (
        not isinstance(file, dict)
        or set(file) != {"name", "size_bytes", "sha256"}
        or file["name"] != TRACE_NAME
        or _integer(file["size_bytes"]) != len(data)
        or file["sha256"] != sha256(data).hexdigest()
    ):
        raise ValueError("phase trace file manifest mismatch")
    events = _events(data, retained=retained)
    _bind_reads(
        events,
        reads,
        collector_start_us=collector_start_us,
        collector_end_us=collector_end_us,
        complete=complete,
    )
    return {
        "trace_complete": complete,
        "events": count,
        "retained": retained,
        "discarded": discarded,
        "largest_interior_gap_phase_overlap": (
            None
            if gap is None or not complete
            else summarize_interval(
                events, lo_ns=gap.lo * 1000, hi_ns=gap.hi * 1000, trace_complete=complete
            )
        ),
        "capture_complete": False,
        "service_qualified": False,
    }
