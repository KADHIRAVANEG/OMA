"""Exact synthetic joint traffic peaks under one shared integer clock offset."""

from dataclasses import dataclass

from oma.sender_burst import max_weighted_overlap


@dataclass(frozen=True)
class Event:
    key: str
    time_us: int
    useful_bytes: int

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("event key must be declared")
        if type(self.time_us) is not int or type(self.useful_bytes) is not int:
            raise ValueError("event requires integer time and bytes")
        if self.useful_bytes <= 0:
            raise ValueError("event useful bytes must be positive")


def peak_at_offset(a: tuple[Event, ...], b: tuple[Event, ...], width_us: int, shift: int) -> int:
    """Weighted peak; simultaneous opposite-direction events are distinct."""
    if type(width_us) is not int or width_us <= 0 or type(shift) is not int:
        raise ValueError("positive width and integer offset required")
    times = [(e.time_us, e.useful_bytes) for e in a]
    times.extend((e.time_us + shift, e.useful_bytes) for e in b)
    return max_weighted_overlap((time - width_us + 1, time, size) for time, size in times)


def offset_candidates(
    a: tuple[Event, ...], b: tuple[Event, ...], width_us: int, lo: int, hi: int
) -> tuple[int, ...]:
    """One offset representative per region of identical window membership."""
    if any(type(v) is not int for v in (width_us, lo, hi)) or width_us <= 0 or lo > hi:
        raise ValueError("positive width and ordered integer offset bounds required")
    candidates = {lo}
    for x in a:
        for y in b:
            start = x.time_us - y.time_us - width_us + 1
            end_after = x.time_us - y.time_us + width_us
            if lo < start <= hi:
                candidates.add(start)
            if lo < end_after <= hi:
                candidates.add(end_after)
    return tuple(sorted(candidates))


def peak_bounds(
    a: tuple[Event, ...], b: tuple[Event, ...], width_us: int, lo: int, hi: int
) -> tuple[int, int]:
    """Exact extrema when all B events share the same, otherwise unknown, translation."""
    peaks = [
        peak_at_offset(a, b, width_us, shift) for shift in offset_candidates(a, b, width_us, lo, hi)
    ]
    return min(peaks), max(peaks)


@dataclass(frozen=True)
class Trace:
    key: str
    run: str
    direction: str
    boundary: str
    profile: str
    start_us: int
    stop_us: int
    complete: bool | None
    events: tuple[Event, ...]

    def __post_init__(self) -> None:
        if any(
            not isinstance(x, str) or not x.strip()
            for x in (self.key, self.run, self.boundary, self.profile)
        ):
            raise ValueError("trace identity, scope and profile must be present")
        if self.direction not in {"ab", "ba"}:
            raise ValueError("direction must be ab or ba")
        if type(self.start_us) is not int or type(self.stop_us) is not int:
            raise ValueError("trace coverage times must be integers")
        if self.start_us >= self.stop_us:
            raise ValueError("trace coverage must have positive duration")
        if type(self.complete) is not bool and self.complete is not None:
            raise ValueError("trace completeness must be boolean or unknown")

    def exclusions(self) -> tuple[str, ...]:
        reasons = []
        if self.complete is not True:
            reasons.append("unknown_or_incomplete_trace")
        if len({e.key for e in self.events}) != len(self.events):
            reasons.append("duplicate_within_direction")
        if any(not self.start_us <= e.time_us < self.stop_us for e in self.events):
            reasons.append("event_outside_capture_coverage")
        return tuple(reasons)


@dataclass(frozen=True)
class Alignment:
    start_us: int
    stop_us: int
    offset_lo_us: int
    offset_hi_us: int
    clock_evidence: str | None

    def __post_init__(self) -> None:
        if any(
            type(x) is not int
            for x in (self.start_us, self.stop_us, self.offset_lo_us, self.offset_hi_us)
        ):
            raise ValueError("coverage and relative offset require integer times")
        if self.start_us >= self.stop_us or self.offset_lo_us > self.offset_hi_us:
            raise ValueError("invalid coverage or offset interval")
        if self.clock_evidence is not None and (
            not isinstance(self.clock_evidence, str) or not self.clock_evidence.strip()
        ):
            raise ValueError("clock evidence label must not be empty")

    def exclusions(self, a: Trace, b: Trace) -> tuple[str, ...]:
        reasons = []
        if self.clock_evidence is None:
            reasons.append("unbounded_relative_clock")
        if not (
            a.start_us <= self.start_us
            and self.stop_us <= a.stop_us
            and b.start_us + self.offset_hi_us <= self.start_us
            and self.stop_us <= b.stop_us + self.offset_lo_us
        ):
            reasons.append("coverage_incomplete_for_some_offsets")
        if any(not self.start_us <= e.time_us < self.stop_us for e in a.events) or any(
            e.time_us + self.offset_lo_us < self.start_us
            or e.time_us + self.offset_hi_us >= self.stop_us
            for e in b.events
        ):
            reasons.append("offset_can_change_analyzed_event_membership")
        return tuple(reasons)


@dataclass(frozen=True)
class Report:
    status: str
    reasons: tuple[str, ...]
    marginal_peaks: tuple[int, int] | None = None
    joint_peak_bounds: tuple[int, int] | None = None


def assess(a: Trace, b: Trace, alignment: Alignment, width_us: int, cap_bytes: int) -> Report:
    if type(width_us) is not int or type(cap_bytes) is not int or width_us <= 0 or cap_bytes < 0:
        raise ValueError("positive integer window width and nonnegative integer cap required")
    reasons = list(alignment.exclusions(a, b))
    reasons.extend(
        f"{label}:{why}" for label, trace in (("a", a), ("b", b)) for why in trace.exclusions()
    )
    if (
        a.key == b.key
        or a.run != b.run
        or (a.direction, b.direction) != ("ab", "ba")
        or a.boundary != b.boundary
        or a.boundary
        not in {"synthetic", "application-send", "tx-sched", "tx-software", "tx-hardware"}
        or a.profile != b.profile
    ):
        reasons.append("direction_run_boundary_or_profile_mismatch")
    if width_us > alignment.stop_us - alignment.start_us:
        reasons.append("window_exceeds_common_coverage")
    if reasons:
        return Report("unqualified", tuple(reasons))
    marginal = peak_at_offset(a.events, (), width_us, 0), peak_at_offset(b.events, (), width_us, 0)
    lo, hi = peak_bounds(
        a.events, b.events, width_us, alignment.offset_lo_us, alignment.offset_hi_us
    )
    status = "within_cap" if hi <= cap_bytes else "above_cap" if lo > cap_bytes else "inconclusive"
    return Report(status, (), marginal, (lo, hi))
