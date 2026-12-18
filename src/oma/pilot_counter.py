"""Offline counter evidence; numerical deltas never establish packet attribution."""

from dataclasses import dataclass
from typing import Literal

DeltaStatus = Literal["exact", "inconsistent", "ambiguous"]


def _nonnegative(value: int, label: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")


@dataclass(frozen=True)
class CounterDelta:
    status: DeltaStatus
    events: int | None
    reason: str


def difference_without_wrap(
    before: int, after: int, *, known_max: int | None = None
) -> CounterDelta:
    """Use only for a separately justified nonwrapping representation."""
    _nonnegative(before, "before")
    _nonnegative(after, "after")
    if known_max is not None:
        _nonnegative(known_max, "known_max")
    delta = after - before
    if delta < 0:
        return CounterDelta("inconsistent", None, "nonwrapping_counter_decreased")
    if known_max is not None and delta > known_max:
        return CounterDelta("inconsistent", None, "above_independent_event_limit")
    return CounterDelta("exact", delta, "nonwrapping_difference")
