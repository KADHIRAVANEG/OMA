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
from oma.pilot_leg_window import Check, TwoSlots, Witness, audit_roster_windows
from oma.pilot_meter_leg import Lineage, bind_lineage


@dataclass(frozen=True)
class EvidenceRow:
    block: str
    record: BlockRecord | None
    timing: Check | None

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
    timing = audit_roster_windows(roster, plans, outcomes, witnesses)
    return tuple(
        EvidenceRow(block.block_id, record, timing[block.block_id])
        for block, record in zip(roster.blocks, bind_records(roster, outcomes), strict=True)
    )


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
    return pairs
