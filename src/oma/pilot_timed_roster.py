"""Optional matched-service power audit with separate timing evidence."""

from dataclasses import dataclass

from oma.pilot_block_roster import (
    BlockRecord,
    MissingMeterEnvelope,
    RatioRange,
    Roster,
    audit,
    bind_records,
    sensitivity,
    tie_threshold,
)
from oma.pilot_leg_window import Check, TwoSlots, Window, Witness, audit_roster_windows, bind
from oma.pilot_meter_leg import Lineage, bind_lineage


@dataclass(frozen=True)
class EvidenceRow:
    block: str
    record: BlockRecord | None
    timing: Check | None
    windows: tuple[Window | None, Window | None]

    @property
    def eligible(self) -> bool:
        return (
            self.record is not None
            and self.record.service == "met"
            and self.timing is not None
            and self.timing.overall == "qualified"
        )


def join_timing(
    roster: Roster,
    plans: tuple[TwoSlots, ...],
    outcomes: tuple[BlockRecord, ...],
    witnesses: tuple[Witness, ...],
) -> tuple[EvidenceRow, ...]:
    """Join on the fixed roster and each outcome's ordered capture identities."""
    if len({plan.clock_epoch for plan in plans}) > 1:
        raise ValueError("fixed roster needs a common clock epoch")
    timing = audit_roster_windows(roster, plans, outcomes, witnesses)
    by_block = {plan.block.block_id: plan for plan in plans}
    by_capture = {witness.capture_id: witness for witness in witnesses}
    rows: list[EvidenceRow] = []
    for block, record in zip(roster.blocks, bind_records(roster, outcomes), strict=True):
        windows: tuple[Window | None, Window | None] = (None, None)
        if record is not None and record.capture_ids is not None:
            evidence = tuple(by_capture[key] for key in record.capture_ids if key in by_capture)
            a, b = bind(by_block[block.block_id], record, evidence)
            windows = a.span if a else None, b.span if b else None
        rows.append(EvidenceRow(block.block_id, record, timing[block.block_id], windows))
    return tuple(rows)


def qualified_records(rows: tuple[EvidenceRow, ...]) -> tuple[BlockRecord, ...]:
    return tuple(r.record for r in rows if r.record is not None and r.eligible)


@dataclass(frozen=True)
class TimedPower:
    measured_blocks: tuple[str, ...]
    missing_meter: tuple[str, ...]
    observed_mean_uw: RatioRange | None
    roster_mean_uw: RatioRange | None


def compare(
    roster: Roster,
    plans: tuple[TwoSlots, ...],
    outcomes: tuple[BlockRecord, ...],
    witnesses: tuple[Witness, ...],
) -> TimedPower:
    eligible = qualified_records(join_timing(roster, plans, outcomes, witnesses))
    result = audit(roster, eligible)
    return TimedPower(
        result.measured_blocks,
        result.missing_meter,
        result.observed_mean_uw,
        result.roster_mean_uw,
    )


@dataclass(frozen=True)
class TimedSensitivity:
    bound_uw: RatioRange | None
    tie_uw: RatioRange | None


def conditional_power(
    roster: Roster,
    plans: tuple[TwoSlots, ...],
    outcomes: tuple[BlockRecord, ...],
    witnesses: tuple[Witness, ...],
    envelopes: tuple[MissingMeterEnvelope, ...],
) -> TimedSensitivity:
    measured_or_missing = qualified_records(join_timing(roster, plans, outcomes, witnesses))
    return TimedSensitivity(
        sensitivity(roster, measured_or_missing, envelopes) if envelopes else None,
        tie_threshold(roster, measured_or_missing),
    )


def qualify_lineage(
    rows: tuple[EvidenceRow, ...],
    entries: tuple[Lineage, ...],
) -> tuple[tuple[Lineage, BlockRecord], ...]:
    """Retain original operands, after rechecking identity against frozen outcomes."""
    records = tuple(row.record for row in rows if row.record is not None)
    eligible = {row.block for row in rows if row.eligible}
    pairs = bind_lineage(records, entries)
    if any(record.block_id not in eligible for _, record in pairs):
        raise ValueError("meter lineage requires timing-qualified service")
    indexed = {row.block: row for row in rows}
    for entry, record in pairs:
        duration = entry.surviving.boundary.duration_us
        for window in indexed[record.block_id].windows:
            if window is None or not (
                window.end_us.lower - window.start_us.upper
                <= duration
                <= window.end_us.upper - window.start_us.lower
            ):
                raise ValueError("meter duration contradicts the bound service window")
    return pairs
