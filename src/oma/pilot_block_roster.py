"""Fixed-roster sensitivity for otherwise qualified pilot block contrasts."""

from dataclasses import dataclass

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
