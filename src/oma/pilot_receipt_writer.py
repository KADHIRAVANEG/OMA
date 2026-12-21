"""Bounded application-receipt CSV writer; no socket or instrument is opened."""

import csv
import io
from dataclasses import dataclass
from typing import Literal, TextIO

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import FRAME_OVERHEAD, MAX_DATAGRAM
from oma.pilot_frame_io import RAW_COLUMNS

Boundary = Literal["one_datagram", "truncated", "unresolved"]


@dataclass(frozen=True)
class RecorderReport:
    observed: int
    written: int
    truncated: int
    unresolved: int
    incompatible_length: int
    over_row_limit: int
    write_failed_records: int
    state: Literal["open", "flushed", "write_fault"]


class RawReceiptWriter:
    """Stage a small shakedown export and preserve declared exclusions separately."""

    def __init__(
        self,
        destination: TextIO,
        *,
        capture: str,
        direction: str,
        epoch: str,
        max_rows: int,
    ) -> None:
        self._scope = (capture, direction, epoch)
        if direction not in ("forward", "reverse") or any(
            not x or x != x.strip() or not x.isprintable() for x in self._scope
        ):
            raise ValueError("capture, ordered direction and clock epoch must be explicit")
        if type(max_rows) is not int or not 1 <= max_rows <= 100_000:
            raise ValueError("max rows must be between 1 and 100000")
        self._destination = destination
        self._limit = max_rows
        self._observed = self._written = 0
        self._truncated = self._unresolved = self._length = self._limit_hits = (
            self._write_failures
        ) = 0
        self._state: Literal["open", "flushed", "write_fault"] = "open"
        self._write(list(RAW_COLUMNS))

    def _write(self, fields: list[str | int]) -> None:
        row = io.StringIO()
        csv.writer(row, lineterminator="\n").writerow(fields)
        value = row.getvalue()
        try:
            if self._destination.write(value) != len(value):
                raise OSError("short write in raw receipt export")
        except (OSError, ValueError):
            self._state = "write_fault"
            raise

    def record(self, time: TimeBounds, data: bytes, *, boundary: Boundary) -> None:
        """A caller must independently establish the boundary and time reference."""
        if self._state != "open":
            raise ValueError("raw receipt writer is not open")
        if boundary not in ("one_datagram", "truncated", "unresolved"):
            raise ValueError("datagram boundary must be explicit")
        if type(data) is not bytes or not isinstance(time, TimeBounds):
            raise ValueError("datagram bytes and bounded time are required")
        self._observed += 1
        if boundary == "truncated":
            self._truncated += 1
        elif boundary == "unresolved":
            self._unresolved += 1
        elif not FRAME_OVERHEAD < len(data) <= MAX_DATAGRAM:
            self._length += 1
        elif self._written == self._limit:
            self._limit_hits += 1
        else:
            try:
                self._write([*self._scope, time.lo, time.hi, data.hex()])
            except (OSError, ValueError):
                self._write_failures += 1
                raise
            self._written += 1

    def flush_and_seal(self) -> RecorderReport:
        """Flush application buffers; does not sync durable media or imply coverage."""
        if self._state != "open":
            raise ValueError("raw receipt writer is not open")
        try:
            self._destination.flush()
        except (OSError, ValueError):
            self._state = "write_fault"
            raise
        self._state = "flushed"
        return self.report()

    def report(self) -> RecorderReport:
        return RecorderReport(
            self._observed,
            self._written,
            self._truncated,
            self._unresolved,
            self._length,
            self._limit_hits,
            self._write_failures,
            self._state,
        )
