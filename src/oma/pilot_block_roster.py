"""Fixed-roster sensitivity for otherwise qualified pilot block contrasts."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval


@dataclass(frozen=True)
class PlannedBlock:
    """One equal-weight planned block, spanning both legs on the roster clock."""

    block_id: str
    span: MeterInterval

    def __post_init__(self) -> None:
        if not self.block_id.strip():
            raise ValueError("planned block needs an identifier")


@dataclass(frozen=True)
class Roster:
    """Freeze the target scope and planned blocks before accepting outcomes."""

    scope: str
    blocks: tuple[PlannedBlock, ...]

    def __post_init__(self) -> None:
        if not self.scope.strip() or not self.blocks:
            raise ValueError("scope and nonempty roster required")
        if len({b.block_id for b in self.blocks}) != len(self.blocks):
            raise ValueError("duplicate planned block")
        spans = sorted((b.span for b in self.blocks), key=lambda s: s.start_us)
        if any(a.end_us > b.start_us for a, b in zip(spans, spans[1:], strict=False)):
            raise ValueError("planned block windows overlap")


Service = Literal["met", "failed", "unknown"]


@dataclass(frozen=True)
class BlockRecord:
    """Externally qualified outcome; positive delta means higher candidate power."""

    block_id: str
    scope: str
    service: Service
    capture_ids: tuple[str, str] | None
    delta_uw: Bounds | None

    def __post_init__(self) -> None:
        if not self.block_id.strip() or not self.scope.strip():
            raise ValueError("record identity and scope required")
        if self.service not in ("met", "failed", "unknown"):
            raise ValueError("unknown service state")
        if self.capture_ids is not None:
            if (
                len(self.capture_ids) != 2
                or not all(value.strip() for value in self.capture_ids)
                or self.capture_ids[0] == self.capture_ids[1]
            ):
                raise ValueError("two distinct leg capture IDs required")
        if self.service == "met" and self.capture_ids is None:
            raise ValueError("matched service requires two linked captures")
        if self.delta_uw is not None and self.service != "met":
            raise ValueError("power contrast requires matched service")


def bind_records(
    roster: Roster, records: tuple[BlockRecord, ...]
) -> tuple[BlockRecord | None, ...]:
    """Preserve absent planned entries and reject cross-block capture reuse."""
    planned = {b.block_id for b in roster.blocks}
    indexed: dict[str, BlockRecord] = {}
    used: set[str] = set()
    for record in records:
        if record.scope != roster.scope or record.block_id not in planned:
            raise ValueError("outcome is outside the planned roster scope")
        if record.block_id in indexed:
            raise ValueError("multiple outcomes for one planned block")
        if record.capture_ids is not None:
            if used.intersection(record.capture_ids):
                raise ValueError("capture reused across blocks")
            used.update(record.capture_ids)
        indexed[record.block_id] = record
    return tuple(indexed.get(b.block_id) for b in roster.blocks)
