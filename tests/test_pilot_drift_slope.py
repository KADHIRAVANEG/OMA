"""Independent exact controls for common Lipschitz drift sensitivity."""

from fractions import Fraction as F

import pytest

from oma.pilot_drift import US_PER_MINUTE, TimedWindow, counterbalanced_timing
from oma.pilot_drift_slope import (
    absolute_linear_integral,
    shared_slope_bias_mw,
    slope_exposure_minutes,
)


def make_windows(starts, widths, *, first="copper"):
    other = "fiber" if first == "copper" else "copper"
    order = (first, other, other, first, other, first, first, other)
    return tuple(
        TimedWindow(str(i), medium, start * US_PER_MINUTE, (start + width) * US_PER_MINUTE)
        for i, (medium, start, width) in enumerate(zip(order, starts, widths, strict=True))
    )


def test_exact_line_crossing():
    assert absolute_linear_integral(F(-1), F(3), F(4)) == 5
    assert absolute_linear_integral(F(-1), F(-3), F(4)) == 8


@pytest.mark.parametrize("first", ["copper", "fiber"])
def test_quadratic_moment_balance_is_not_slope_immunity(first):
    windows = make_windows(range(0, 80, 10), [2] * 8, first=first)
    moments = counterbalanced_timing(windows, origin_us=0, first=first)
    assert moments.delta_minutes == moments.delta_minutes_squared == 0
    assert slope_exposure_minutes(windows, first=first) == 10
    assert shared_slope_bias_mw(windows, first=first, slope_mw_per_minute=2) == 20
    # Actually attain the upper contrast with slope selected by pair order,
    # independent direct means of the resulting piecewise linear drift.
    drift = F(0)
    means = {"copper": [], "fiber": []}
    for j in range(0, 8, 2):
        w1, w2 = windows[j : j + 2]
        slope = 2 if w1.medium == "copper" else -2
        for w in (w1, w2):
            midpoint = F(w.start_us + w.end_us - 2 * w1.start_us, 2 * US_PER_MINUTE)
            means[w.medium].append(drift + slope * midpoint)
        drift += slope * F(w2.end_us - w1.start_us, US_PER_MINUTE)
    assert (sum(means["fiber"]) - sum(means["copper"])) / 4 == 20


def test_unequal_widths_and_gaps():
    starts = [0, 3, 7, 20, 30, 37, 42, 55]
    widths = [1, 2, 3, 1, 2, 3, 1, 4]
    windows = make_windows(starts, widths)
    # Integral unsigned occupancy on each disjoint consecutive opposing pair
    # equals the quarter-weight times separation of the segment centroids.
    expected = sum(
        (F(starts[j + 1] - starts[j]) + F(widths[j + 1] - widths[j], 2)) / 4 for j in range(0, 8, 2)
    )
    assert slope_exposure_minutes(windows, first="copper") == expected
    translated = make_windows([s - 100 for s in starts], widths)
    assert slope_exposure_minutes(translated, first="copper") == expected
    assert shared_slope_bias_mw(windows, first="copper", slope_mw_per_minute=0) == 0


@pytest.mark.parametrize("value", [-1, True, 0.1])
def test_invalid_slope(value):
    with pytest.raises(ValueError):
        shared_slope_bias_mw(
            make_windows(range(0, 80, 10), [2] * 8), first="copper", slope_mw_per_minute=value
        )


def test_incomplete_block_rejected():
    windows = make_windows(range(0, 80, 10), [2] * 8)
    with pytest.raises(ValueError):
        slope_exposure_minutes(windows[:-1], first="copper")
