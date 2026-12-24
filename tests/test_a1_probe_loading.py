"""Independent loaded nodal and conservative margin controls."""

from fractions import Fraction as F
from itertools import product

import pytest

from oma.a1_dual_window import SenseDivider
from oma.a1_probe_loading import example, probe_threshold_v, required_probe_resistance_ohm


@pytest.mark.parametrize("top", [53600, 58298, 86600, 93100])
def test_loaded_threshold_corners_by_nodal_equation(top):
    d = SenseDivider(top)
    lo, hi = probe_threshold_v(d, probe_min_ohm=9950000, probe_max_ohm=10050000)
    minima = maxima = False
    for t, b, p, i, ref in product(
        (F(top) * F(".9975"), F(top) * F("1.0025")),
        (F(9975), F(10025)),
        (F(9950000), F(10050000)),
        (-F(".0000001"), F(".0000001")),
        (F(".4975"), F(".5025")),
    ):
        denom = 1 / t + 1 / b + 1 / p
        a, z = (lo / t - i) / denom, (hi / t - i) / denom
        assert a <= ref <= z
        minima |= a == ref
        maxima |= z == ref
    assert minima and maxima


def test_nominal_ten_meg_probe_can_change_conditional_uv_verdict():
    r = example()
    assert r["unloaded_margin_v"] > 0
    assert r["loaded_margin_v"] < 0
    assert float(r["loaded_margin_v"]) == pytest.approx(-0.00093694589)
    assert float(r["required_probe_strict_min_ohm"]) == pytest.approx(15196984.38)
    assert float(r["required_probe_strict_min_with_half_mv_reserve_ohm"]) == pytest.approx(
        21148388.93
    )
    d = SenseDivider(53600)
    assert probe_threshold_v(d, probe_min_ohm=22000000, probe_max_ohm=22000000)[1] < F(
        "3.216050908"
    )
    assert required_probe_resistance_ohm(d, lowest_assumed_rail_v=F("3.2")) is None
    assert not r["hardware_validated"]


@pytest.mark.parametrize("lo,hi", [(0, 100), (100, 99), (True, 100)])
def test_bad_probe_bounds(lo, hi):
    with pytest.raises(ValueError):
        probe_threshold_v(SenseDivider(53600), probe_min_ohm=lo, probe_max_ohm=hi)
