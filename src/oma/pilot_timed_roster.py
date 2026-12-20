"""Optional matched-service power audit with separate timing evidence."""

from dataclasses import dataclass

from oma.pilot_block_roster import BlockRecord, Roster, bind_records
from oma.pilot_leg_window import Check, TwoSlots, Witness, audit_roster_windows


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
