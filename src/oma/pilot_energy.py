"""Conservative metrology bounds for separately logged pilot observations."""

from fractions import Fraction

from oma.paired_link import MICROS_PER_SECOND, IntegerBounds


def alignment_envelope(
    measured_uj: IntegerBounds,
    *,
    start_error_us: int,
    end_error_us: int,
    peak_power_uw: int,
) -> IntegerBounds:
    """Widen integrated energy for independently bounded boundary displacement.

    Use a verified upper limit on nonnegative power across both uncertain edges
    of the same electrical boundary. This does not locate the traffic window or
    cover an unbounded power excursion, missing data, or errors in duration.
    """
    for value in (start_error_us, end_error_us):
        if type(value) is not int or value < 0:
            raise ValueError("edge error must be a nonnegative integer in microseconds")
    if type(peak_power_uw) is not int or peak_power_uw <= 0:
        raise ValueError("peak power must be a positive integer in microwatts")
    numerator = (start_error_us + end_error_us) * peak_power_uw
    error_uj = (numerator + MICROS_PER_SECOND - 1) // MICROS_PER_SECOND
    return IntegerBounds(max(0, measured_uj.lo - error_uj), measured_uj.hi + error_uj)


def average_power_w(
    energy_uj: IntegerBounds, elapsed_us: IntegerBounds
) -> tuple[Fraction, Fraction]:
    """Bound reported average watts; do not use watts as a substitute for J/bit."""
    if elapsed_us.lo <= 0:
        raise ValueError("elapsed time must have a positive lower bound")
    # Microjoules per microsecond are watts.
    return Fraction(energy_uj.lo, elapsed_us.hi), Fraction(energy_uj.hi, elapsed_us.lo)
