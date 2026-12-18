"""Exact synthetic timing fixtures."""

from fractions import Fraction

import pytest

from oma.pilot_drift import US_PER_MINUTE, TimedWindow, time_moments


def test_uniform_time_moments_include_window_width():
    window = TimedWindow("first", "copper", 0, 2 * US_PER_MINUTE)
    assert time_moments(window, origin_us=0) == (1, Fraction(4, 3))
    assert time_moments(window, origin_us=US_PER_MINUTE) == (0, Fraction(1, 3))


@pytest.mark.parametrize("start,end", [(1, 1), (2, 1), (0, True), (0, 1.5)])
def test_invalid_time_windows_are_rejected(start, end):
    with pytest.raises(ValueError):
        TimedWindow("first", "copper", start, end)
