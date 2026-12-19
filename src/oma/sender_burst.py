"""Deterministic sliding-window offered payload at a declared sender boundary."""

from collections import defaultdict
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
