from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import pytest

from oma.directional_calibration import (
    CalibrationPlan,
    HoldoutPlan,
    Sample,
    assess,
    assess_holdout,
    interaction_w,
    interior_residual_w,
    qualify,
)


def test_interaction_bounds_match_all_corners():
    terms = (F(2), F(3)), (F(5), F(7)), (F(6), F(10)), (F(13), F(29))
    corners = [a - b - c + d for a, b, c, d in product(*terms)]
    assert interaction_w(*terms) == (min(corners), max(corners)) == (F(-2), F(21))


def test_interaction_rejects_reversed_power():
    with pytest.raises(ValueError, match="power bounds"):
        interaction_w((F(2), F(1)), *((F(1), F(2)),) * 3)


def test_plan_matches_each_direction_not_just_total():
    plan = CalibrationPlan("switches+copper", "pair-ac", "fixed-udp", 300, 200, 100_000, F(1, 20))
    assert plan.rates("idle") == (0, 0)
    assert plan.rates("ab") == (300, 0)
    assert plan.rates("ba") == (0, 200)
    assert plan.rates("duplex") == (300, 200)
    with pytest.raises(ValueError, match="positive integers"):
        CalibrationPlan("pair", "ac", "udp", True, 200, 100_000, F(1, 20))


def sample(role, start, ab, ba, power, *, complete=True, scope="pair-ac"):
    return Sample(
        role, role, "pair", scope, "udp", start, start + 1_000_000, ab, ba, power, complete
    )


def test_sample_derives_exact_directional_rates_from_unique_useful_bits():
    row = Sample("ab", "run1", "pair", "pair-ac", "udp", 9, 12, 1, 0, (F(4), F(4)), True)
    assert row.rates_bps == (F(1_000_000, 3), F(0))
    with pytest.raises(ValueError, match="time and delivered"):
        sample("ab", 0, True, 0, (F(4), F(4)))


def roster():
    return (
        CalibrationPlan("pair", "pair-ac", "udp", 300, 200, 1_000_000, F(1, 20)),
        (
            sample("idle", 0, 0, 0, (F(4), F(4))),
            sample("ab", 1_000_000, 300, 0, (F(5), F(5))),
            sample("ba", 2_000_000, 0, 200, (F(6), F(6))),
            sample("duplex", 3_000_000, 300, 200, (F(7), F(7))),
        ),
    )


def test_gate_rejects_equal_aggregate_but_different_directional_service():
    plan, rows = roster()
    assert not qualify(plan, rows[::-1])
    changed = replace(rows[-1], ab_bits=299, ba_bits=201)
    assert qualify(plan, (*rows[:-1], changed)) == ("duplex:directional_service_mismatch",)


def test_gate_rejects_scope_unknown_duplicate_and_overlap():
    plan, rows = roster()
    changed = replace(
        rows[-1], capture="idle", scope="one-box", complete=None, start_us=1, stop_us=1_000_001
    )
    assert qualify(plan, (*rows[:-1], changed)) == (
        "duplicate_capture",
        "overlapping_windows",
        "duplex:scope_or_profile_mismatch",
        "duplex:incomplete_or_unknown_evidence",
    )
    assert qualify(plan, rows[:-1]) == ("calibration_roster_mismatch",)


@pytest.mark.parametrize(
    ("duplex", "expected"),
    [
        ((F("7.03"), F("7.05")), "within_margin"),
        ((F("7.05"), F("7.06")), "inconclusive"),
        ((F("7.06"), F("7.10")), "outside_margin"),
        ((F("6.86"), F("6.94")), "outside_margin"),
        ((F("6.8"), F("7.2")), "inconclusive"),
    ],
)
def test_bound_must_be_entirely_inside_to_call_tolerance_met(duplex, expected):
    plan, rows = roster()
    decision = assess(plan, (*rows[:-1], replace(rows[-1], power_w=duplex)))
    assert decision.status == expected
    assert decision.residual_w == (duplex[0] - 7, duplex[1] - 7)


def test_assess_withholds_residual_on_missing_state():
    plan, rows = roster()
    decision = assess(plan, rows[:3])
    assert decision.status == "unqualified"
    assert decision.residual_w is None


def test_uncertain_idle_is_not_counted_three_times():
    estimate = interior_residual_w(
        (F(2), F(4)), (F(6), F(6)), (F(8), F(8)), (F(7), F(7)), F(1, 2), F(1, 2)
    )
    assert estimate == (F(0), F(0))


@pytest.mark.parametrize(("x", "y"), [(F(1, 4), F(1, 2)), (F(3, 4), F(4, 5))])
def test_interior_residual_corners_on_both_sides_of_sum_one(x, y):
    terms = (F(3), F(4)), (F(5), F(6)), (F(8), F(9)), (F(6), F(8))
    exact = [o - (i + x * (a - i) + y * (b - i)) for i, a, b, o in product(*terms)]
    assert interior_residual_w(*terms, x, y) == (min(exact), max(exact))


def test_interior_screen_does_not_accept_endpoints_as_holdout():
    with pytest.raises(ValueError, match="strictly interior"):
        interior_residual_w(*((F(2), F(4)),) * 4, F(1), F(1, 3))


def test_clean_corner_can_hide_interior_coupling():
    plan, rows = roster()
    held_out = sample("holdout", 4_000_000, 150, 100, (F("5.7"), F("5.7")))
    assert assess(plan, rows).status == "within_margin"
    decision = assess_holdout(plan, rows, HoldoutPlan(150, 100), held_out)
    assert decision.residual_w == (F("0.2"), F("0.2"))
    assert decision.status == "outside_margin"


def test_holdout_does_not_accept_reused_evidence_or_wrong_mix():
    plan, rows = roster()
    held_out = replace(sample("holdout", 2_000_000, 149, 101, (F("5.5"), F("5.5"))), capture="ba")
    decision = assess_holdout(plan, rows, HoldoutPlan(150, 100), held_out)
    assert decision.reasons == (
        "holdout:duplicate_capture",
        "holdout:overlapping_window",
        "holdout:directional_service_mismatch",
    )
    assert decision.residual_w is None
