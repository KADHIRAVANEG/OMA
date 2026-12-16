"""Synthetic qualification fixtures, not measured link performance."""

import pytest

from oma.paired_link import IntegerBounds, Observation, qualification


def make(forward, reverse, duration=1_000_000, qualified=True):
    return Observation(duration, IntegerBounds(*forward), IntegerBounds(*reverse), qualified)


def test_equal_rates_allow_different_window_durations():
    copper = make((1000, 1000), (800, 800))
    optical = make((2000, 2000), (1600, 1600), duration=2_000_000)
    assert qualification(copper, optical, minimum_bps=800, tolerance_ppm=0) == ()


def test_equal_aggregate_rates_do_not_hide_directional_mismatch():
    copper = make((1100, 1100), (900, 900))
    optical = make((900, 900), (1100, 1100))
    assert qualification(copper, optical, minimum_bps=800, tolerance_ppm=0) == (
        "forward_rates_not_matched",
        "reverse_rates_not_matched",
    )


def test_tolerance_includes_equality_but_uses_conservative_rate_edges():
    copper = make((990, 1000), (1000, 1000))
    optical = make((1000, 1000), (1000, 1000))
    assert qualification(copper, optical, minimum_bps=990, tolerance_ppm=10_000) == ()
    assert qualification(copper, optical, minimum_bps=990, tolerance_ppm=9_999) == (
        "forward_rates_not_matched",
    )


def test_service_and_minimum_rate_gate_survive_a_perfect_match():
    copper = make((100, 100), (100, 100), qualified=False)
    optical = make((100, 100), (100, 100))
    assert qualification(copper, optical, minimum_bps=101, tolerance_ppm=0) == (
        "copper_service_unqualified",
        "forward_below_minimum_rate",
        "reverse_below_minimum_rate",
    )


@pytest.mark.parametrize("lo,hi", [(-1, 0), (2, 1), (0, True), (0.5, 1)])
def test_reject_invalid_integer_bounds(lo, hi):
    with pytest.raises(ValueError, match="ordered nonnegative integers"):
        IntegerBounds(lo, hi)
