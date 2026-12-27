"""Exact controls for reference-divider sensitivity and a shared power allocation."""

from fractions import Fraction as F
from itertools import product


def test_m2_static_divider_box_uses_the_actual_independent_corners():
    low_fb, high_fb = F(591, 1000), F(609, 1000)
    top = (9900, 10100)
    bottom = (2178, 2222)
    corners = [fb * (1 + F(r1, r2)) for fb, r1, r2 in product((low_fb, high_fb), top, bottom)]
    assert min(corners) == low_fb * (1 + F(top[0], bottom[1]))
    assert max(corners) == high_fb * (1 + F(top[1], bottom[0]))
    assert F("3.2241683") < min(corners) < F("3.2241684")
    assert F("3.4331046") < max(corners) < F("3.4331047")
    assert F(3, 5) * (1 + F(10000, 2200)) == F(183, 55)


def test_local_rail_allocation_consumes_upstream_budget_even_at_unity_efficiency():
    output = F(33, 10) * 3
    assert output == F(99, 10)
    assert 15 - output == F(51, 10)
    assert 15 - output / F(4, 5) == F(21, 8)
    assert 25 - output == F(151, 10)
    assert 25 - output / F(4, 5) == F(101, 8)
    # An invented host load of 5 W clears an ideal power sum but not the
    # same 15 W allocation at the illustrative 80% local converter efficiency.
    assert 5 + output < 15 < 5 + output / F(4, 5)
