"""Exact synthetic timing fixtures."""

from fractions import Fraction

import pytest

from oma.pilot_drift import (
    US_PER_MINUTE,
    TimedWindow,
    block_timing,
    counterbalanced_timing,
    time_moments,
)


def test_uniform_time_moments_include_window_width():
    window = TimedWindow("first", "copper", 0, 2 * US_PER_MINUTE)
    assert time_moments(window, origin_us=0) == (1, Fraction(4, 3))
    assert time_moments(window, origin_us=US_PER_MINUTE) == (0, Fraction(1, 3))


@pytest.mark.parametrize("start,end", [(1, 1), (2, 1), (0, True), (0, 1.5)])
def test_invalid_time_windows_are_rejected(start, end):
    with pytest.raises(ValueError):
        TimedWindow("first", "copper", start, end)


def test_equal_midpoints_by_medium_do_not_establish_equal_second_moments():
    # Both sets have t=0 as the mean. Only copper uses the longer windows.
    start_end = [(-4, -2), (-2, -1), (1, 2), (2, 4)]
    windows = tuple(
        TimedWindow(str(i), medium, start * US_PER_MINUTE, end * US_PER_MINUTE)
        for i, (medium, (start, end)) in enumerate(
            zip(("copper", "fiber", "fiber", "copper"), start_end, strict=True)
        )
    )
    result = block_timing(windows, origin_us=0)
    assert result.delta_minutes == 0
    assert result.delta_minutes_squared == -7


def test_timing_block_rejects_duplicate_ids_overlap_and_missing_medium():
    a = TimedWindow("a", "copper", 0, 2)
    with pytest.raises(ValueError, match="duplicate"):
        block_timing((a, TimedWindow("a", "fiber", 2, 3)), origin_us=0)
    with pytest.raises(ValueError, match="overlap or are out of order"):
        block_timing((a, TimedWindow("b", "fiber", 1, 3)), origin_us=0)
    with pytest.raises(ValueError, match="both media"):
        block_timing((a,), origin_us=0)


def make_block(final_minute=70):
    minutes = (0, 10, 20, 30, 40, 50, 60, final_minute)
    order = ("copper", "fiber", "fiber", "copper", "fiber", "copper", "copper", "fiber")
    return tuple(
        TimedWindow(str(i), medium, (mid - 1) * US_PER_MINUTE, (mid + 1) * US_PER_MINUTE)
        for i, (mid, medium) in enumerate(zip(minutes, order, strict=True))
    )


def test_declared_sequence_rejects_missing_or_unexpected_runs():
    windows = make_block()
    result = counterbalanced_timing(windows, origin_us=0, first="copper")
    assert (result.copper_runs, result.fiber_runs) == (4, 4)
    assert (result.delta_minutes, result.delta_minutes_squared) == (0, 0)
    with pytest.raises(ValueError, match="complete"):
        counterbalanced_timing(windows[1:], origin_us=0, first="copper")
    with pytest.raises(ValueError, match="declared order"):
        counterbalanced_timing(windows, origin_us=0, first="fiber")
