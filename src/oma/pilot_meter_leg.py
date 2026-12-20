"""Derive a conditional missing-meter contrast with both operands traceable."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds

Arm = Literal["reference", "candidate"]


@dataclass(frozen=True)
class Leg:
    """Externally bound identity of one service-qualified leg."""

    block: str
    scope: str
    arm: Arm
    service_capture: str

    def __post_init__(self) -> None:
        if not all(x.strip() for x in (self.block, self.scope, self.service_capture)):
            raise ValueError("leg requires block, scope and service capture")
        if self.arm not in ("reference", "candidate"):
            raise ValueError("unknown comparison arm")


def candidate_minus_reference(reference_uw: Bounds, candidate_uw: Bounds) -> Bounds:
    """Interval subtraction without assuming shared calibration cancellation."""
    if min(reference_uw.lower, candidate_uw.lower) < 0:
        raise ValueError("absolute mean input power cannot be negative")
    return Bounds(candidate_uw.lower - reference_uw.upper, candidate_uw.upper - reference_uw.lower)


@dataclass(frozen=True)
class Boundary:
    """Shared electrical plane and service-window duration for both arms."""

    plane: str
    duration_us: int

    def __post_init__(self) -> None:
        if not self.plane.strip() or type(self.duration_us) is not int or self.duration_us <= 0:
            raise ValueError("positive duration and named power boundary required")


@dataclass(frozen=True)
class SurvivingMeterLeg:
    leg: Leg
    boundary: Boundary
    meter_record: str
    power_uw: Bounds

    def __post_init__(self) -> None:
        if not self.meter_record.strip() or self.power_uw.lower < 0:
            raise ValueError("retained meter record and absolute power bounds required")
