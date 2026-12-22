"""Deterministic sliding-window offered payload at a declared sender boundary."""

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass


def max_weighted_overlap(ranges: Iterable[tuple[int, int, int]]) -> int:
    """Maximum summed weight of inclusive integer ranges; empty ranges add nothing."""
    changes: dict[int, int] = defaultdict(int)
    for first, last, weight in ranges:
        if any(type(v) is not int for v in (first, last, weight)) or weight < 0:
            raise ValueError("integer starts and nonnegative integer weights required")
        if first <= last:
            changes[first] += weight
            changes[last + 1] -= weight
    active = peak = 0
    for event in sorted(changes):
        active += changes[event]
        peak = max(peak, active)
    return peak


@dataclass(frozen=True)
class Departure:
    """A single datagram's unique capture key, bounded event time and useful payload."""

    key: str
    earliest_us: int
    latest_us: int
    useful_bytes: int

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("departure must have a capture key")
        if any(type(v) is not int for v in (self.earliest_us, self.latest_us, self.useful_bytes)):
            raise ValueError("event bounds and payload must be integers")
        if self.earliest_us > self.latest_us or self.useful_bytes <= 0:
            raise ValueError("invalid bounded departure or payload size")

    def starts(self, width_us: int, *, certain: bool) -> tuple[int, int, int]:
        """Integer starts covering the entire event interval, or intersecting it."""
        lo, hi = self.earliest_us, self.latest_us
        return (
            (hi - width_us + 1, lo, self.useful_bytes)
            if certain
            else (
                lo - width_us + 1,
                hi,
                self.useful_bytes,
            )
        )


def peak_bytes(
    events: tuple[Departure, ...], *, start_us: int, stop_us: int, width_us: int
) -> tuple[int, int]:
    """Lower/upper bounds over entirely observed sliding windows."""
    if any(type(v) is not int for v in (start_us, stop_us, width_us)):
        raise ValueError("capture and window times must be integers")
    if not 0 < width_us <= stop_us - start_us:
        raise ValueError("window width must fit the capture")
    if any(e.earliest_us < start_us or e.latest_us >= stop_us for e in events):
        raise ValueError("uncertain event crosses capture boundary")

    def peak(certain: bool) -> int:
        ranges = (e.starts(width_us, certain=certain) for e in events)
        return max_weighted_overlap(
            (max(lo, start_us), min(hi, stop_us - width_us), weight) for lo, hi, weight in ranges
        )

    return peak(True), peak(False)


@dataclass(frozen=True)
class Capture:
    capture_id: str
    boundary: str
    direction: str
    profile: str
    start_us: int
    stop_us: int
    complete: bool | None
    events: tuple[Departure, ...]

    def __post_init__(self) -> None:
        strings = self.capture_id, self.boundary, self.direction, self.profile
        if any(not isinstance(s, str) or not s.strip() for s in strings):
            raise ValueError("capture identity and scope must be declared")
        if self.direction not in {"ab", "ba"}:
            raise ValueError("use a single declared direction per capture")
        if type(self.start_us) is not int or type(self.stop_us) is not int:
            raise ValueError("capture times must be integer microseconds")
        if self.stop_us <= self.start_us:
            raise ValueError("capture must have positive duration")
        if type(self.complete) is not bool and self.complete is not None:
            raise ValueError("completeness must be true, false or unknown")

    @property
    def duration_us(self) -> int:
        return self.stop_us - self.start_us

    @property
    def total_bytes(self) -> int:
        return sum(e.useful_bytes for e in self.events)

    def exclusions(self) -> tuple[str, ...]:
        reasons = []
        if self.boundary not in {
            "synthetic",
            "application-send",
            "tx-sched",
            "tx-software",
            "tx-hardware",
        }:
            reasons.append("not_a_supported_sender_boundary")
        if self.complete is not True:
            reasons.append("incomplete_or_unknown_capture")
        if len({e.key for e in self.events}) != len(self.events):
            reasons.append("duplicate_event_key")
        if any(e.earliest_us < self.start_us or e.latest_us >= self.stop_us for e in self.events):
            reasons.append("uncertain_capture_membership")
        return tuple(reasons)


@dataclass(frozen=True)
class Cap:
    window_us: int
    useful_bytes: int

    def __post_init__(self) -> None:
        if type(self.window_us) is not int or type(self.useful_bytes) is not int:
            raise ValueError("cap duration and payload must be integers")
        if self.window_us <= 0 or self.useful_bytes < 0:
            raise ValueError("cap requires positive duration and nonnegative payload")


@dataclass(frozen=True)
class Result:
    status: str
    peak: tuple[int, int] | None = None
    reasons: tuple[str, ...] = ()


def assess(capture: Capture, cap: Cap) -> Result:
    reasons = capture.exclusions()
    if cap.window_us > capture.duration_us:
        reasons += ("window_exceeds_capture",)
    if reasons:
        return Result("unqualified", reasons=reasons)
    peak = peak_bytes(
        capture.events, start_us=capture.start_us, stop_us=capture.stop_us, width_us=cap.window_us
    )
    if peak[1] <= cap.useful_bytes:
        return Result("within_cap", peak)
    if peak[0] > cap.useful_bytes:
        return Result("above_cap", peak)
    return Result("inconclusive", peak)


def _pair_scope_reasons(left: Capture, right: Capture) -> list[str]:
    reasons = []
    if left.capture_id == right.capture_id:
        reasons.append("capture_reused")
    if (left.boundary, left.direction, left.profile) != (
        right.boundary,
        right.direction,
        right.profile,
    ):
        reasons.append("direction_boundary_or_profile_mismatch")
    return reasons


def assess_pair(left: Capture, right: Capture, cap: Cap) -> Result:
    """Screen a common offered-load cap, not equality of delivered traffic shapes."""
    reasons = _pair_scope_reasons(left, right)
    if left.duration_us != right.duration_us or left.total_bytes != right.total_bytes:
        reasons.append("duration_or_offered_bytes_mismatch")
    results = assess(left, cap), assess(right, cap)
    for label, result in zip(("left", "right"), results, strict=True):
        reasons.extend(f"{label}:{reason}" for reason in result.reasons)
    if reasons:
        return Result("unqualified", reasons=tuple(reasons))
    if any(r.status == "above_cap" for r in results):
        return Result("cap_violated")
    if all(r.status == "within_cap" for r in results):
        return Result("both_within_cap")
    return Result("inconclusive")


PacketSizes = tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class PacketShape:
    """Observed offered counts keyed by useful bytes per datagram."""

    status: str
    left: PacketSizes | None = None
    right: PacketSizes | None = None
    reasons: tuple[str, ...] = ()


def compare_packet_shape(left: Capture, right: Capture) -> PacketShape:
    """Require equal observation duration and compare exact size counts, not pacing."""
    reasons = _pair_scope_reasons(left, right)
    if left.duration_us != right.duration_us:
        reasons.append("unequal_capture_duration")
    for label, capture in (("left", left), ("right", right)):
        reasons.extend(f"{label}:{reason}" for reason in capture.exclusions())
        if not capture.events:
            reasons.append(f"{label}:no_offered_datagrams")
    if reasons:
        return PacketShape("unqualified", reasons=tuple(reasons))

    def histogram(capture: Capture) -> PacketSizes:
        return tuple(sorted(Counter(event.useful_bytes for event in capture.events).items()))

    a, b = histogram(left), histogram(right)
    return PacketShape("same_size_counts" if a == b else "different_size_counts", a, b)
