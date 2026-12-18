"""Audit physical link history without treating carryover as a correction."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from oma.pilot_drift import Medium, TimedWindow

Exposure = Literal["switched", "reset", "initial", "unchanged", "unknown", "disrupted"]


@dataclass(frozen=True)
class LinkEvent:
    """One completed switch, reset, or break in known continuity on the window clock."""

    event_id: str
    start_us: int
    end_us: int
    after: Medium | None

    def __post_init__(self) -> None:
        if not isinstance(self.event_id, str) or not self.event_id.strip():
            raise ValueError("event_id must be nonempty")
        if type(self.start_us) is not int or type(self.end_us) is not int:
            raise ValueError("event timestamps must be integer microseconds")
        if self.start_us >= self.end_us:
            raise ValueError("event start must precede the end")
        if self.after not in ("copper", "fiber", None):
            raise ValueError("event's resulting medium must be copper, fiber or unknown")


@dataclass(frozen=True)
class WindowHistory:
    """Physical state evidence for a single accepted, labeled window."""

    run_id: str
    medium: Medium
    exposure: Exposure
    event_id: str | None
    settling_us: int | None
    event_predecessor: Medium | None = None
    completed_event_ids: tuple[str, ...] = ()
    overlapping_event_ids: tuple[str, ...] = ()


def trace_history(
    windows: tuple[TimedWindow, ...],
    events: tuple[LinkEvent, ...],
    *,
    initial: Medium | None = None,
) -> tuple[WindowHistory, ...]:
    """Join accepted windows to a complete physical-event log, not accepted neighbors."""
    if initial not in ("copper", "fiber", None):
        raise ValueError("initial medium must be copper, fiber or unknown")
    if len({e.event_id for e in events}) != len(events):
        raise ValueError("duplicate event_id")
    if any(a.end_us > b.start_us for a, b in zip(events, events[1:], strict=False)):
        raise ValueError("physical events overlap or are out of order")
    if len({w.run_id for w in windows}) != len(windows):
        raise ValueError("duplicate run_id")
    if any(a.end_us > b.start_us for a, b in zip(windows, windows[1:], strict=False)):
        raise ValueError("windows overlap or are out of order")

    current = initial
    previous_event: LinkEvent | None = None
    predecessor: Medium | None = None
    exposure: Exposure = "initial" if current is not None else "unknown"
    next_event = 0
    rows = []
    for window in windows:
        cursor = next_event
        while next_event < len(events) and events[next_event].end_us <= window.start_us:
            completed = events[next_event]
            if current is None or completed.after is None:
                exposure = "unknown"
            elif completed.after == current:
                exposure = "reset"
            else:
                exposure = "switched"
            predecessor, current, previous_event = current, completed.after, completed
            next_event += 1
        completed_ids = tuple(event.event_id for event in events[cursor:next_event])
        end = next_event
        while end < len(events) and events[end].start_us < window.end_us:
            end += 1
        overlapping = tuple(event.event_id for event in events[next_event:end])
        if overlapping:
            rows.append(
                WindowHistory(
                    window.run_id,
                    window.medium,
                    "disrupted",
                    overlapping[0],
                    None,
                    completed_event_ids=completed_ids,
                    overlapping_event_ids=overlapping,
                )
            )
            continue
        if current is not None and window.medium != current:
            raise ValueError(f"logged medium disagrees with window {window.run_id}")
        rows.append(
            WindowHistory(
                window.run_id,
                window.medium,
                exposure,
                previous_event.event_id if previous_event else None,
                window.start_us - previous_event.end_us
                if previous_event and current is not None
                else None,
                predecessor,
                completed_event_ids=completed_ids,
            )
        )
        if current is not None:
            exposure = "unchanged"
    return tuple(rows)


@dataclass(frozen=True)
class ExposureCounts:
    """One count per accepted window, by history label."""

    initial: int
    unchanged: int
    switched: int
    reset: int
    unknown: int
    disrupted: int


def count_exposures(history: tuple[WindowHistory, ...], *, medium: Medium) -> ExposureCounts:
    """Summarize coverage, not a corrected or causal power difference."""
    if medium not in ("copper", "fiber"):
        raise ValueError("medium must be copper or fiber")
    counts = Counter(r.exposure for r in history if r.medium == medium)
    return ExposureCounts(
        initial=counts["initial"],
        unchanged=counts["unchanged"],
        switched=counts["switched"],
        reset=counts["reset"],
        unknown=counts["unknown"],
        disrupted=counts["disrupted"],
    )


def settling_issues(
    history: tuple[WindowHistory, ...],
    *,
    copper_min_us: int,
    fiber_min_us: int,
) -> tuple[tuple[str, str], ...]:
    """Check supplied settling minima and retain exact reasons, not an energy ranking."""
    for value in (copper_min_us, fiber_min_us):
        if type(value) is not int or value < 0:
            raise ValueError("settling minima must be nonnegative integer microseconds")
    issues = []
    for row in history:
        minimum = copper_min_us if row.medium == "copper" else fiber_min_us
        if row.exposure == "disrupted":
            issues.append((row.run_id, "event_overlaps_window"))
        elif row.exposure == "unknown":
            issues.append((row.run_id, "unknown_link_history"))
        elif row.settling_us is None:
            issues.append((row.run_id, "unknown_settling_time"))
        elif row.settling_us < minimum:
            issues.append((row.run_id, "below_settling_minimum"))
    return tuple(issues)


@dataclass(frozen=True)
class ObservedSpan:
    """Operator-declared continuous observation interval on the shared clock."""

    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if type(self.start_us) is not int or type(self.end_us) is not int:
            raise ValueError("observation span requires integer microseconds")
        if self.start_us >= self.end_us:
            raise ValueError("observation start must precede its end")

    def covers(self, *, start_us: int, end_us: int) -> bool:
        return self.start_us <= start_us < end_us <= self.end_us


def coverage_issues(
    windows: tuple[TimedWindow, ...],
    events: tuple[LinkEvent, ...],
    span: ObservedSpan | None,
) -> tuple[tuple[str, str], ...]:
    """Report missing span coverage; a declaration is not proof the log is complete."""
    if span is None:
        return tuple((window.run_id, "unknown_capture_span") for window in windows)
    if any(not span.covers(start_us=event.start_us, end_us=event.end_us) for event in events):
        raise ValueError("logged event lies outside the observed span")
    return tuple(
        (window.run_id, "window_outside_capture_span")
        for window in windows
        if not span.covers(start_us=window.start_us, end_us=window.end_us)
    )
