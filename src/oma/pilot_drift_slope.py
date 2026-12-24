"""Deterministic worst-case shared slope-bounded drift of mean window watts.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from fractions import Fraction

from oma.pilot_drift import US_PER_MINUTE, Medium, TimedWindow, counterbalanced_timing


def absolute_linear_integral(a: Fraction, b: Fraction, duration: Fraction) -> Fraction:
    """Exact integral of absolute value of the line between its endpoints."""
    if duration < 0:
        raise ValueError("Nonnegative duration required")
    if a * b < 0:
        return duration * (a * a + b * b) / (2 * (abs(a) + abs(b)))
    return duration * (abs(a) + abs(b)) / 2


def slope_exposure_minutes(windows: tuple[TimedWindow, ...], *, first: Medium) -> Fraction:
    """Integral of absolute signed occupancy CDF for the declared accepted block.

    Equal weight per window within each medium; uniform time weighting within
    each accepted window. Not energy per bit or weighted/pooled observations.
    """
    timing = counterbalanced_timing(windows, origin_us=0, first=first)
    area = Fraction(0)
    cumulative = Fraction(0)
    previous_end = windows[0].start_us
    for w in windows:
        gap = Fraction(w.start_us - previous_end, US_PER_MINUTE)
        area += abs(cumulative) * gap
        next_cumulative = cumulative + (
            Fraction(1, timing.fiber_runs)
            if w.medium == "fiber"
            else Fraction(-1, timing.copper_runs)
        )
        width = Fraction(w.end_us - w.start_us, US_PER_MINUTE)
        area += absolute_linear_integral(cumulative, next_cumulative, width)
        cumulative = next_cumulative
        previous_end = w.end_us
    assert cumulative == 0
    return area


def shared_slope_bias_mw(
    windows: tuple[TimedWindow, ...], *, first: Medium, slope_mw_per_minute: int | Fraction
) -> Fraction:
    """Worst absolute contrast bias with independently justified |d'(t)| bound."""
    if (
        type(slope_mw_per_minute) is not int and not isinstance(slope_mw_per_minute, Fraction)
    ) or slope_mw_per_minute < 0:
        raise ValueError("Slope limit must be nonnegative and exact")
    return slope_exposure_minutes(windows, first=first) * slope_mw_per_minute
