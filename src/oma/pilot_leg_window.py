"""Bind two-leg pilot captures to their declared slots on one clock."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import BlockRecord, PlannedBlock, Roster, bind_records

State = Literal["qualified", "unresolved", "rejected"]


@dataclass(frozen=True)
class Window:
    """Rectangular bounds on the endpoints of one nonempty half-open capture."""

    start_us: Bounds
    end_us: Bounds

    def __post_init__(self) -> None:
        if self.start_us.upper >= self.end_us.lower:
            raise ValueError("all admissible capture durations must be positive")


def containment(observed: Window, planned: MeterInterval) -> State:
    """Classify every/some/no admissible endpoint realizations as inside."""
    start, end = observed.start_us, observed.end_us
    if start.upper < planned.start_us or end.lower > planned.end_us:
        return "rejected"
    if start.lower >= planned.start_us and end.upper <= planned.end_us:
        return "qualified"
    return "unresolved"


@dataclass(frozen=True)
class TwoSlots:
    """Role-labelled predeclared windows within one planned power block."""

    block: PlannedBlock
    scope: str
    clock_epoch: str
    reference: MeterInterval
    candidate: MeterInterval
    minimum_gap_us: int

    def __post_init__(self) -> None:
        if not self.scope.strip() or not self.clock_epoch.strip():
            raise ValueError("plan requires scope and clock epoch")
        if type(self.minimum_gap_us) is not int or self.minimum_gap_us < 0:
            raise ValueError("minimum gap must be a nonnegative integer")
        for slot in (self.reference, self.candidate):
            if slot.start_us < self.block.span.start_us or slot.end_us > self.block.span.end_us:
                raise ValueError("planned leg slot lies outside its block")
        first, second = sorted((self.reference, self.candidate), key=lambda x: x.start_us)
        if second.start_us - first.end_us < self.minimum_gap_us:
            raise ValueError("planned leg slots violate minimum separation")


def separation(first: Window, second: Window, minimum_us: int) -> tuple[State, Bounds]:
    """Bound the signed second-start minus first-end interval."""
    if type(minimum_us) is not int or minimum_us < 0:
        raise ValueError("minimum gap must be a nonnegative integer")
    gap = Bounds(
        second.start_us.lower - first.end_us.upper,
        second.start_us.upper - first.end_us.lower,
    )
    status: State = "unresolved"
    if gap.lower >= minimum_us:
        status = "qualified"
    elif gap.upper < minimum_us:
        status = "rejected"
    return status, gap


@dataclass(frozen=True)
class Witness:
    """Capture ID with independently validated time evidence."""

    capture_id: str
    clock_epoch: str
    span: Window

    def __post_init__(self) -> None:
        if not self.capture_id.strip() or not self.clock_epoch.strip():
            raise ValueError("witness requires capture and clock identity")


def bind(
    plan: TwoSlots, record: BlockRecord, witnesses: tuple[Witness, ...]
) -> tuple[Witness | None, Witness | None]:
    """Check the same scope and bind in reference/candidate order."""
    if (record.block_id, record.scope) != (plan.block.block_id, plan.scope):
        raise ValueError("outcome must belong to this planned block")
    ids = record.capture_ids
    index: dict[str, Witness] = {}
    for witness in witnesses:
        if ids is None or witness.capture_id not in ids or witness.clock_epoch != plan.clock_epoch:
            raise ValueError("foreign capture or clock epoch")
        if witness.capture_id in index:
            raise ValueError("duplicate clock witness")
        index[witness.capture_id] = witness
    return (None, None) if ids is None else (index.get(ids[0]), index.get(ids[1]))


@dataclass(frozen=True)
class Check:
    reference: State
    candidate: State
    separation: State
    gap_us: Bounds | None
    overall: State


def assess(plan: TwoSlots, record: BlockRecord, witnesses: tuple[Witness, ...]) -> Check:
    """An unresolved time witness can never promote a roster outcome."""
    ref, cand = bind(plan, record, witnesses)
    ref_state = containment(ref.span, plan.reference) if ref is not None else "unresolved"
    cand_state = containment(cand.span, plan.candidate) if cand is not None else "unresolved"
    gap_state: State = "unresolved"
    gap = None
    if ref is not None and cand is not None:
        first, second = (
            (ref, cand) if plan.reference.start_us < plan.candidate.start_us else (cand, ref)
        )
        gap_state, gap = separation(first.span, second.span, plan.minimum_gap_us)
    states = (ref_state, cand_state, gap_state)
    overall: State = "unresolved"
    if "rejected" in states:
        overall = "rejected"
    elif all(s == "qualified" for s in states):
        overall = "qualified"
    return Check(ref_state, cand_state, gap_state, gap, overall)


def audit_roster_windows(
    roster: Roster,
    plans: tuple[TwoSlots, ...],
    outcomes: tuple[BlockRecord, ...],
    witnesses: tuple[Witness, ...],
) -> dict[str, Check | None]:
    """Keep unobserved planned blocks visible, never reuse a capture across blocks."""
    indexed = {p.block.block_id: p for p in plans}
    if len(indexed) != len(plans) or set(indexed) != {b.block_id for b in roster.blocks}:
        raise ValueError("exactly one two-slot plan required per roster block")
    records = bind_records(roster, outcomes)
    capture_ids = {k for r in outcomes for k in (r.capture_ids or ())}
    if any(w.capture_id not in capture_ids for w in witnesses):
        raise ValueError("witness has no roster outcome")
    result: dict[str, Check | None] = {}
    for b, outcome in zip(roster.blocks, records, strict=True):
        plan = indexed[b.block_id]
        if plan.block != b or plan.scope != roster.scope:
            raise ValueError("two-slot plan does not match the frozen block")
        evidence = (
            tuple(w for w in witnesses if w.capture_id in (outcome.capture_ids or ()))
            if outcome
            else ()
        )
        result[b.block_id] = assess(plan, outcome, evidence) if outcome is not None else None
    return result
