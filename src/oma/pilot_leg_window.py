"""Bind two-leg pilot captures to their declared slots on one clock."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval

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
