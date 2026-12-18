"""Offline same-medium reconnect controls; these do not establish media savings."""

from dataclasses import dataclass
from fractions import Fraction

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
