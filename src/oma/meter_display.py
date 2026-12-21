"""Normalize a cumulative energy export without assuming its units or rounding."""

from fractions import Fraction

from oma.meter_counter import MICROJOULES_PER_WATT_HOUR, rounded_wh_bounds
from oma.paired_link import IntegerBounds

_SCALES = {"mWh": Fraction(1, 1000), "Wh": Fraction(1), "kWh": Fraction(1000)}


def reading_bounds(
    reading: Fraction, *, increment: Fraction, unit: str, quantization: str
) -> IntegerBounds:
    """Return outward energy bounds for a documented positive-input quantizer."""
    if unit not in _SCALES:
        raise ValueError("expected real energy unit mWh, Wh or kWh")
    if not isinstance(reading, Fraction) or not isinstance(increment, Fraction):
        raise ValueError("exact reading and increment required")
    scale = _SCALES[unit]
    if quantization == "nearest":
        return rounded_wh_bounds(reading * scale, increment_wh=increment * scale)
    if quantization != "truncate":
        raise ValueError("quantization must be documented as nearest or truncate")
    if reading < 0 or increment <= 0 or (reading / increment).denominator != 1:
        raise ValueError("reading must lie on a positive increment grid")
    multiplier = scale * MICROJOULES_PER_WATT_HOUR
    lo = reading * multiplier
    hi = (reading + increment) * multiplier
    # Close the open upper edge conservatively for downstream interval arithmetic.
    return IntegerBounds(lo.numerator // lo.denominator, -(-hi.numerator // hi.denominator))
