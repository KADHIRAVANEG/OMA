from fractions import Fraction

from oma.paired_link import IntegerBounds as Bounds
from oma.pilot_reconnect import PowerChange, reconnect_power_change


def test_reconnect_uses_each_duration_and_bounds_signed_and_absolute_changes():
    assert reconnect_power_change(
        Bounds(790, 810), Bounds(100, 100), Bounds(1600, 1630), Bounds(200, 200)
    ) == PowerChange(Fraction(-100), Fraction(250), Fraction(0), Fraction(250))


def test_reconnect_negative_direction_reflects_to_absolute_floor():
    assert reconnect_power_change(
        Bounds(800, 810), Bounds(100, 100), Bounds(760, 770), Bounds(100, 100)
    ) == PowerChange(Fraction(-500), Fraction(-300), Fraction(300), Fraction(500))


def test_duration_bounds_are_not_replaced_with_the_midpoint():
    change = reconnect_power_change(Bounds(9, 9), Bounds(2, 3), Bounds(12, 12), Bounds(3, 4))
    assert change == PowerChange(Fraction(-1500), Fraction(1000), Fraction(0), Fraction(1500))


def test_cumulative_display_alone_can_outsize_a_useful_effect():
    from oma.pilot_reconnect import ShakedownBudget, display_preflight_mw

    budget = ShakedownBudget(minimum_effect_mw=100, acceptable_reconnect_mw=40)
    assert (
        display_preflight_mw(
            resolution_wh=Fraction(1, 100),
            before_duration_us=600_000_000,
            after_duration_us=600_000_000,
        )
        == 120
        > budget.minimum_effect_mw
    )
    assert (
        display_preflight_mw(
            resolution_wh=Fraction(1, 100),
            before_duration_us=1_200_000_000,
            after_duration_us=600_000_000,
        )
        == 90
        > budget.acceptable_reconnect_mw
    )


def test_reconnect_budget_leaves_headroom_for_other_comparison_uncertainty():
    import pytest

    from oma.pilot_reconnect import ShakedownBudget

    for ceiling in (0, 100, 101, True):
        with pytest.raises(ValueError, match="below the useful effect"):
            ShakedownBudget(100, ceiling)


def _window(run_id, start, *, profile="load", medium="copper", energy=None):
    from oma.pilot_drift import TimedWindow
    from oma.pilot_reconnect import BenchWindow

    return BenchWindow(
        TimedWindow(run_id, medium, start, start + 100),
        profile,
        "setup",
        "meter-boundary",
        "clock",
        energy or Bounds(800, 800),
        Bounds(100, 100),
        "linked_idle" if profile == "linked-idle" else "qualified_load",
    )


def test_same_medium_control_requires_coverage_boundary_clock_and_service():
    from dataclasses import replace

    from oma.pilot_reconnect import comparability_issues

    before, after = _window("a", 0), _window("b", 140)
    assert comparability_issues(before, after) == ()
    assert comparability_issues(before, replace(after, energy_uj=None)) == (
        "meter_coverage_unknown",
    )
    assert comparability_issues(before, replace(after, boundary_id="different")) == (
        "setup_or_boundary_changed",
    )
    assert comparability_issues(before, replace(after, clock_id="other-clock")) == (
        "clock_changed",
    )
    assert comparability_issues(before, _window("b", 40, medium="fiber")) == (
        "medium_or_profile_changed",
        "windows_not_ordered",
    )
    assert comparability_issues(before, replace(after, service="linked_idle")) == (
        "after_service_unqualified",
    )
