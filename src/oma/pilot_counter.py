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


class CounterTimeError(ValueError):
    """A typed reason for unusable counter timing evidence."""


@dataclass(frozen=True)
class ReadTime:
    clock_id: str
    earliest_us: int
    latest_us: int

    def __post_init__(self) -> None:
        if not isinstance(self.clock_id, str) or not self.clock_id.strip():
            raise ValueError("counter clock_id is required")
        if type(self.earliest_us) is not int or type(self.latest_us) is not int:
            raise ValueError("read bounds require integer microseconds")
        if self.earliest_us > self.latest_us:
            raise ValueError("counter read bounds are reversed")


@dataclass(frozen=True)
class TrialTime:
    clock_id: str
    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        ReadTime(self.clock_id, self.start_us, self.end_us)
        if self.start_us == self.end_us:
            raise ValueError("trial needs a positive duration")


Placement = Literal["equal", "surrounds", "inside", "disjoint", "uncertain_overlap"]


def read_placement(before: ReadTime, after: ReadTime, trial: TrialTime) -> Placement:
    """Compare the half-open event intervals (start, end] on an aligned clock."""
    if before.clock_id != after.clock_id or before.clock_id != trial.clock_id:
        raise CounterTimeError("counter_clock_not_aligned")
    if before.latest_us >= after.earliest_us:
        raise CounterTimeError("counter_read_order_not_established")
    if (
        before.earliest_us == before.latest_us == trial.start_us
        and after.earliest_us == after.latest_us == trial.end_us
    ):
        return "equal"
    if before.latest_us <= trial.start_us and after.earliest_us >= trial.end_us:
        return "surrounds"
    if before.earliest_us >= trial.start_us and after.latest_us <= trial.end_us:
        return "inside"
    if after.latest_us <= trial.start_us or before.earliest_us >= trial.end_us:
        return "disjoint"
    return "uncertain_overlap"


@dataclass(frozen=True)
class TrialCount:
    lo: int
    hi: int | None


def trial_event_bounds(observed: int, placement: Placement) -> TrialCount:
    """Project a verified nonnegative sample delta without assuming event times."""
    _nonnegative(observed, "observed")
    match placement:
        case "equal":
            return TrialCount(observed, observed)
        case "surrounds":
            return TrialCount(0, observed)
        case "inside":
            return TrialCount(observed, None)
        case "disjoint" | "uncertain_overlap":
            return TrialCount(0, None)
    raise ValueError("unknown read placement")


@dataclass(frozen=True)
class CounterSample:
    identity: CounterIdentity
    epoch: str | None
    time: ReadTime
    value: int | None

    def __post_init__(self) -> None:
        if self.epoch is not None and (
            not isinstance(self.epoch, str) or not self.epoch or self.epoch.strip() != self.epoch
        ):
            raise ValueError("counter epoch must be a canonical nonempty string or null")
        if self.value is not None:
            _nonnegative(self.value, "counter value")


@dataclass(frozen=True)
class CounterRepresentation:
    width_bits: int | None
    basis: str
    max_events: int | None = None
    max_events_basis: str | None = None

    def __post_init__(self) -> None:
        if self.width_bits is not None and (
            type(self.width_bits) is not int or not 1 <= self.width_bits <= 64
        ):
            raise ValueError("width_bits must be an integer from 1 to 64")
        if not isinstance(self.basis, str) or not self.basis.strip():
            raise ValueError("counter representation evidence is required")
        if self.max_events is None:
            if self.max_events_basis is not None:
                raise ValueError("event-limit evidence without a limit")
        else:
            _nonnegative(self.max_events, "max_events")
            if not isinstance(self.max_events_basis, str) or not self.max_events_basis.strip():
                raise ValueError("a maximum needs independent event-limit evidence")


EvidenceStatus = Literal[
    "scoped_events_observed",
    "no_scoped_events_in_trial",
    "scoped_activity_unresolved",
    "unusable",
]


@dataclass(frozen=True)
class CounterEvidence:
    status: EvidenceStatus
    reason: str
    placement: Placement | None = None
    sample_events: int | None = None
    trial_events: TrialCount | None = None


def assess_counter(
    before: CounterSample,
    after: CounterSample,
    trial: TrialTime,
    representation: CounterRepresentation,
    *,
    trial_run_id: str,
) -> CounterEvidence:
    issue = continuity_issue(
        before.identity, after.identity, before_epoch=before.epoch, after_epoch=after.epoch
    )
    if issue is not None:
        return CounterEvidence("unusable", issue)
    if before.identity.run_id != trial_run_id:
        return CounterEvidence("unusable", "counter_not_bound_to_trial_run")
    if before.value is None or after.value is None:
        return CounterEvidence("unusable", "counter_read_unavailable")
    try:
        placement = read_placement(before.time, after.time, trial)
    except CounterTimeError as error:
        return CounterEvidence("unusable", str(error))
    if representation.width_bits is None:
        count = difference_without_wrap(
            before.value, after.value, known_max=representation.max_events
        )
    else:
        count = difference_modulo(
            before.value,
            after.value,
            width_bits=representation.width_bits,
            known_max=representation.max_events,
        )
    if count.events is None:
        return CounterEvidence("unusable", count.reason, placement)
    bounds = trial_event_bounds(count.events, placement)
    if bounds.lo > 0:
        status: EvidenceStatus = "scoped_events_observed"
    elif bounds.hi == 0:
        status = "no_scoped_events_in_trial"
    else:
        status = "scoped_activity_unresolved"
    return CounterEvidence(status, count.reason, placement, count.events, bounds)
