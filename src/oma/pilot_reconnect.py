"""Offline same-medium reconnect controls; these do not establish media savings."""

from dataclasses import dataclass
from fractions import Fraction

from oma.meter_counter import paired_display_resolution_w
from oma.paired_link import IntegerBounds
from oma.pilot_energy import average_power_w


@dataclass(frozen=True)
class PowerChange:
    signed_lo_mw: Fraction
    signed_hi_mw: Fraction
    absolute_lo_mw: Fraction
    absolute_hi_mw: Fraction


def reconnect_power_change(
    before_energy_uj: IntegerBounds,
    before_elapsed_us: IntegerBounds,
    after_energy_uj: IntegerBounds,
    after_elapsed_us: IntegerBounds,
) -> PowerChange:
    """Bound after-minus-before average power with no cancellation assumed."""
    a, b = average_power_w(before_energy_uj, before_elapsed_us)
    c, d = average_power_w(after_energy_uj, after_elapsed_us)
    lo, hi = (c - b) * 1000, (d - a) * 1000
    return PowerChange(lo, hi, max(Fraction(0), lo, -hi), max(abs(lo), abs(hi)))


@dataclass(frozen=True)
class ShakedownBudget:
    """Requirements, not an estimate of instrument or setup uncertainty."""

    minimum_effect_mw: int
    acceptable_reconnect_mw: int

    def __post_init__(self) -> None:
        if (
            type(self.minimum_effect_mw) is not int
            or type(self.acceptable_reconnect_mw) is not int
            or not 0 < self.acceptable_reconnect_mw < self.minimum_effect_mw
        ):
            raise ValueError("reconnect ceiling must be positive and below the useful effect")


def display_preflight_mw(
    *,
    resolution_wh: Fraction,
    before_duration_us: int,
    after_duration_us: int,
) -> Fraction:
    """A design bound for nearest-rounded cumulative display, not extra measured error."""
    return 1000 * paired_display_resolution_w(
        resolution_wh,
        resolution_wh,
        copper_duration_us=before_duration_us,
        fiber_duration_us=after_duration_us,
    )
