"""Offline energy comparison to an independent, bounded reference profile."""

from dataclasses import dataclass
from typing import Literal

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval, find_gaps

Classification = Literal["within_budget", "outside_budget", "unresolved", "unavailable"]


@dataclass(frozen=True)
class ReferencePower:
    """Bounds on active power over the entire declared support."""

    support: MeterInterval
    active_uw: Bounds

    def __post_init__(self) -> None:
        if self.active_uw.lower < 0:
            raise ValueError("this check only covers nonnegative import power")


@dataclass(frozen=True)
class TransferResult:
    status: Classification
    reference_pj: Bounds | None = None
    discrepancy_pj: Bounds | None = None


def check_transfer(
    window: MeterInterval,
    reference: tuple[ReferencePower, ...],
    indicated_window: MeterInterval,
    indicated_pj: Bounds,
    *,
    independently_aligned: bool | None,
    budget_pj: int,
) -> TransferResult:
    """Compare meter minus reference over identical support, never fill gaps."""
    if type(budget_pj) is not int or budget_pj < 0 or indicated_pj.lower < 0:
        raise ValueError("energy and discrepancy budget must be nonnegative")
    if independently_aligned is not True or window != indicated_window:
        return TransferResult("unavailable")
    if find_gaps(window, tuple(row.support for row in reference)):
        return TransferResult("unavailable")
    reference_pj = Bounds(
        sum(row.support.duration_us * row.active_uw.lower for row in reference),
        sum(row.support.duration_us * row.active_uw.upper for row in reference),
    )
    error = Bounds(
        indicated_pj.lower - reference_pj.upper,
        indicated_pj.upper - reference_pj.lower,
    )
    if error.upper < -budget_pj or error.lower > budget_pj:
        status: Classification = "outside_budget"
    elif error.lower >= -budget_pj and error.upper <= budget_pj:
        status = "within_budget"
    else:
        status = "unresolved"
    return TransferResult(status, reference_pj, error)
