"""Deterministic sliding-window offered payload at a declared sender boundary."""

from collections import defaultdict
from collections.abc import Iterable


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
