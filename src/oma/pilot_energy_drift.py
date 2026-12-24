"""Conditional additive power drift sensitivity of mean-window J/bit.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from dataclasses import dataclass
from fractions import Fraction

from oma.pilot_drift import Medium, TimedWindow, counterbalanced_timing, time_moments


@dataclass(frozen=True)
class ExactServiceWindow:
    """Accepted time/unique delivered payload count, after independent service checks."""

    window: TimedWindow
    delivered_bits: int
    service_qualified: bool

    def __post_init__(self) -> None:
        if type(self.delivered_bits) is not int or self.delivered_bits <= 0:
            raise ValueError("Exact positive useful delivered bits required")
        if self.service_qualified is not True:
            raise ValueError("Independent service qualification required")

    def factors(self, *, origin_us: int) -> tuple[Fraction, Fraction, Fraction]:
        # 1 mW * 1 microsecond = 1000 pJ. Divide energy by exact useful bits.
        scale = Fraction(1000 * (self.window.end_us - self.window.start_us), self.delivered_bits)
        t, t2 = time_moments(self.window, origin_us=origin_us)
        return scale, scale * t, scale * t2


@dataclass(frozen=True)
class EnergyDriftFactors:
    """Fiber-minus-copper mean window coefficients in pJ/bit per drift coefficient."""

    offset: Fraction
    linear: Fraction
    quadratic: Fraction

    def bound_pj_per_bit(
        self,
        *,
        offset_mw: int | Fraction,
        linear_mw_per_min: int | Fraction,
        quadratic_mw_per_min2: int | Fraction,
    ) -> Fraction:
        limits = (offset_mw, linear_mw_per_min, quadratic_mw_per_min2)
        if any((type(x) is not int and not isinstance(x, Fraction)) or x < 0 for x in limits):
            raise ValueError("Drift limits must be nonnegative exact numbers")
        return (
            abs(self.offset) * offset_mw
            + abs(self.linear) * linear_mw_per_min
            + abs(self.quadratic) * quadratic_mw_per_min2
        )


def energy_drift_factors(
    observations: tuple[ExactServiceWindow, ...], *, origin_us: int, first: Medium
) -> EnergyDriftFactors:
    """Exact drift factors for equally weighted mean E/B, not pooled E/B or mean watts.

    Only an accepted complete ABBA/BAAB sequence with exact common-clock window
    durations and delivered counts is in scope. Unknown counts, uncertainty in
    time or service, and carryover are not repaired by this diagnostic.
    """
    counterbalanced_timing(tuple(o.window for o in observations), origin_us=origin_us, first=first)
    copper = [o.factors(origin_us=origin_us) for o in observations if o.window.medium == "copper"]
    fiber = [o.factors(origin_us=origin_us) for o in observations if o.window.medium == "fiber"]

    def delta(index: int) -> Fraction:
        return sum((row[index] for row in fiber), start=Fraction(0)) / len(fiber) - sum(
            (row[index] for row in copper), start=Fraction(0)
        ) / len(copper)

    return EnergyDriftFactors(delta(0), delta(1), delta(2))
