"""Bind two-leg pilot captures to their declared slots on one clock."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import PlannedBlock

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
