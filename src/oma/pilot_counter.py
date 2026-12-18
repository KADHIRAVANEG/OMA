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


def difference_modulo(
    before: int, after: int, *, width_bits: int, known_max: int | None
) -> CounterDelta:
    """Infer a delta only when exactly one residue is within the event bound."""
    if type(width_bits) is not int or not 1 <= width_bits <= 64:
        raise ValueError("width_bits must be an integer from 1 to 64")
    modulus = 1 << width_bits
    for value, label in ((before, "before"), (after, "after")):
        _nonnegative(value, label)
        if value >= modulus:
            raise ValueError(f"{label} does not fit the declared counter width")
    if known_max is None:
        return CounterDelta("ambiguous", None, "modular_counter_missing_event_limit")
    _nonnegative(known_max, "known_max")
    residue = (after - before) % modulus
    if residue > known_max:
        return CounterDelta("inconsistent", None, "above_independent_event_limit")
    if residue + modulus <= known_max:
        return CounterDelta("ambiguous", None, "multiple_modular_deltas_possible")
    return CounterDelta("exact", residue, "unique_modular_difference")


@dataclass(frozen=True)
class CounterIdentity:
    run_id: str
    host_id: str
    scope: Literal["namespace", "interface", "socket"]
    scope_id: str
    source: str
    counter: str

    def __post_init__(self) -> None:
        if self.scope not in ("namespace", "interface", "socket"):
            raise ValueError("unknown counter scope")
        for value in (self.run_id, self.host_id, self.scope_id, self.source, self.counter):
            if not isinstance(value, str) or not value or value.strip() != value:
                raise ValueError("counter identity fields must be nonempty canonical strings")


def continuity_issue(
    before: CounterIdentity,
    after: CounterIdentity,
    *,
    before_epoch: str | None,
    after_epoch: str | None,
) -> str | None:
    """The epoch is external evidence, independent of the raw values."""
    if before != after:
        return "counter_identity_changed"
    if not before_epoch or not after_epoch:
        return "counter_epoch_not_established"
    if before_epoch != after_epoch:
        return "counter_epoch_changed"
    return None
