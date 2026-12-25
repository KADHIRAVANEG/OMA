"""Optional bounded in-memory collector-call trace, not capture qualification."""

import csv
import json
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from typing import Literal

Phase = Literal["read", "empty", "record", "sleep"]
MAX_EVENTS = 65_536
TRACE_NAME = "collector-phases.csv"
TRACE_REPORT = "collector-phases.json"
COLUMNS = ["phase", "direction", "before_ns", "after_ns", "thread_cpu_ns"]


@dataclass(frozen=True, slots=True)
class Event:
    phase: Phase
    direction: str
    before_ns: int
    after_ns: int
    thread_cpu_ns: int | None = None

    def __post_init__(self) -> None:
        if self.phase not in ("read", "empty", "record", "sleep"):
            raise ValueError("invalid collector phase")
        if self.direction not in (("",) if self.phase == "sleep" else ("forward", "reverse")):
            raise ValueError("invalid phase direction")
        if (
            type(self.before_ns) is not int
            or type(self.after_ns) is not int
            or not 0 <= self.before_ns <= self.after_ns
        ):
            raise ValueError("invalid monotonic phase envelope")
        if self.phase == "record":
            if (
                type(self.thread_cpu_ns) is not int
                or not 0 <= self.thread_cpu_ns <= self.after_ns - self.before_ns
            ):
                raise ValueError("thread CPU delta outside record wall-time envelope")
        elif self.thread_cpu_ns is not None:
            raise ValueError("thread CPU delta is recorded only for writer calls")


class PhaseTrace:
    """Exactly one collector thread appends; export only after it has joined.

    An overflow does not affect packet handling; discarded events are counted
    and the diagnostic is marked incomplete. This is not a durable log or
    source authentication mechanism.
    """

    def __init__(self, cap: int = MAX_EVENTS) -> None:
        if type(cap) is not int or not 1 <= cap <= MAX_EVENTS:
            raise ValueError("phase trace capacity outside finite bound")
        self._rows: list[Event | None] = [None] * cap
        self._seen = 0
        self._last_end: int | None = None
        self._exported = False

    def add(self, event: Event) -> None:
        if self._exported:
            raise ValueError("phase trace already exported")
        if self._last_end is not None and event.before_ns < self._last_end:
            raise ValueError("collector phases must be serial")
        self._last_end = event.after_ns
        if self._seen < len(self._rows):
            self._rows[self._seen] = event
        self._seen += 1

    def export(self, directory: Path) -> dict[str, object]:
        if self._exported:
            raise ValueError("phase trace already exported")
        self._exported = True
        path = directory / TRACE_NAME
        retained = min(self._seen, len(self._rows))
        with path.open("x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(COLUMNS)
            for index in range(retained):
                row = self._rows[index]
                assert row is not None
                writer.writerow(
                    (row.phase, row.direction, row.before_ns, row.after_ns, row.thread_cpu_ns)
                )
        with path.open("rb") as f:
            digest = file_digest(f, "sha256").hexdigest()
        report = {
            "classification": "local_collector_phase_diagnostic_only",
            "trace_complete": self._seen == retained,
            "capacity": len(self._rows),
            "events": self._seen,
            "retained": retained,
            "discarded": self._seen - retained,
            "file": {"name": TRACE_NAME, "size_bytes": path.stat().st_size, "sha256": digest},
            "capture_complete": False,
            "service_qualified": False,
        }
        staging = directory / (TRACE_REPORT + ".pending")
        with staging.open("x", encoding="utf-8") as f:
            f.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
        staging.rename(directory / TRACE_REPORT)
        return report


def summarize_interval(
    events: tuple[Event, ...], *, lo_ns: int, hi_ns: int, trace_complete: bool
) -> dict[str, object]:
    """Intersect observed serial brackets with one interval, never infer a cause.

    CPU time cannot be prorated to a clipped record call. Any uncovered
    remainder is unallocated, not measured idle. An incomplete diagnostic
    cannot qualify a phase partition.
    """
    if trace_complete is not True:
        raise ValueError("phase trace incomplete")
    if type(lo_ns) is not int or type(hi_ns) is not int or not 0 <= lo_ns < hi_ns:
        raise ValueError("ordered interval required")
    phases: tuple[Phase, ...] = ("read", "empty", "record", "sleep")
    overlap = dict.fromkeys(phases, 0)
    whole_writer_cpu = 0
    previous = 0
    for event in events:
        if event.before_ns < previous:
            raise ValueError("collector phases must be serial")
        previous = event.after_ns
        span = max(0, min(hi_ns, event.after_ns) - max(lo_ns, event.before_ns))
        overlap[event.phase] += span
        if event.thread_cpu_ns is not None and lo_ns <= event.before_ns <= event.after_ns <= hi_ns:
            whole_writer_cpu += event.thread_cpu_ns
    return {
        "phase_overlap_ns": overlap,
        "unallocated_ns": hi_ns - lo_ns - sum(overlap.values()),
        "whole_writer_thread_cpu_ns": whole_writer_cpu,
    }
