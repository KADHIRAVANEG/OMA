"""Exact static A5 divider screening and independent feasible-path controls."""

from fractions import Fraction as F
from itertools import product

import pytest

from oma.a1_a5_offfeed import comparison, conditional_off_envelope, positive_top_feed_a
from oma.a1_dual_window import SenseDivider


def test_higher_impedance_static_tradeoff():
    r = comparison()
    old = r["candidates"]["earlier"]
    new = r["candidates"]["higher_impedance"]
    assert old["conditional_off_zero_other_feed"]["equilibrium_upper_v"] > F(".26")
    assert new["divider_thresholds"]["static_trip_guarded"]
    assert new["divider_thresholds"]["assumed_range_inside_all_thresholds"]
    result = new["conditional_off_zero_other_feed"]
    assert float(result["top_feed_max_a"] * 10**6) == pytest.approx(29.19663163)
    assert float(result["equilibrium_upper_v"]) == pytest.approx(0.06487491548)
    assert float(result["strict_other_feed_ceiling_a"] * 10**6) == pytest.approx(15.80786882)
    assert new["conditional_off_10ua_other_feed"]["inside_off_limit_conditionally"]
    assert not new["conditional_off_20ua_other_feed"]["inside_off_limit_conditionally"]
    assert not r["hardware_validated"]


def test_independent_corner_injection_model_and_boundary():
    uv, ov = SenseDivider(348000, 40200), SenseDivider(374000, 40200)
    ceiling = positive_top_feed_a((uv, ov), F("5.25"))
    # All positive feed through intact top paths, no negative tap voltage.
    for ru, ro, vu, vo in product(
        (F(348000) * F(".9975"), F(348000) * F("1.0025")),
        (F(374000) * F(".9975"), F(374000) * F("1.0025")),
        (F(0), F(".1"), F(".5")),
        (F(0), F(".1"), F(".5")),
    ):
        assert (F("5.25") - vu) / ru + (F("5.25") - vo) / ro <= ceiling
    budget = F(".1") / 2222 - ceiling
    result = conditional_off_envelope(
        top_feed_a=ceiling, other_feed_a=budget, bleed_max_ohm=F(2222), off_limit_v=F(".1")
    )
    assert result["equilibrium_upper_v"] == F(".1")
    assert not result["inside_off_limit_conditionally"]


def test_tighter_current_budget_is_required_for_static_margin():
    from oma.a1_dual_window import window_report

    # Merely scaling resistance up without reducing tap leakage is insufficient.
    report = window_report(
        SenseDivider(348000, 40200),
        SenseDivider(374000, 40200),
        allowed_min_v=F("4.75"),
        allowed_max_v=F("5.25"),
        assumed_min_v=F("4.90"),
        assumed_max_v=F("5.08"),
    )
    assert not (report["static_trip_guarded"] and report["assumed_range_inside_all_thresholds"])


@pytest.mark.parametrize("invalid", [-F(1), True])
def test_invalid_current_rejected(invalid):
    with pytest.raises(ValueError):
        conditional_off_envelope(
            top_feed_a=invalid, other_feed_a=F(0), bleed_max_ohm=F(2222), off_limit_v=F(".1")
        )
