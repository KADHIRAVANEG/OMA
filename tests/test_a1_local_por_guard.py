from fractions import Fraction as F

import pytest

from oma.a1_local_por_guard import (
    B_POLICY_MIN,
    falling_bounds,
    linear_ramp_screen,
    pullup_limit,
    pullup_within_limit,
)


def test_listed_guard_is_not_full_b_window() -> None:
    assert falling_bounds(F(3)) == (F(2955, 1000), F(3045, 1000))
    assert falling_bounds(F(3))[0] < B_POLICY_MIN
    assert falling_bounds(F(315, 100))[0] == F(310275, 100000)
    assert falling_bounds(F(32, 10)) == (F(3152, 1000), F(3248, 1000))
    assert falling_bounds(F(32, 10))[0] >= B_POLICY_MIN
    with pytest.raises(ValueError, match="grid"):
        falling_bounds(F(319, 100))


def test_local_pullup_avoids_independent_supply_outside_limit() -> None:
    assert pullup_limit(F(0)) == 0
    assert not pullup_within_limit(F(0), F(33, 10))
    assert not pullup_within_limit(F(1), F(33, 10))
    assert pullup_within_limit(F(11, 6), F(33, 10))
    for v in (F(0), F(1, 10), F(1), F(2), F(33, 10), F(3465, 1000)):
        assert pullup_within_limit(v, v)
    assert not pullup_within_limit(F(37, 10), F(37, 10))


def test_ideal_linear_examples_do_not_prove_arbitrary_ramps() -> None:
    assert linear_ramp_screen(F(33, 10), 1_000_000) == (F(33, 10000), False, True, False)
    assert linear_ramp_screen(F(33, 10), 500_000) == (F(33, 5000), True, True, False)
    assert linear_ramp_screen(F(33, 10), 1000) == (F(33, 10), True, True, True)
    assert linear_ramp_screen(F(33, 10), 100) == (F(33), True, False, True)
    assert linear_ramp_screen(F(4), 1_000_000)[1] is False
    assert linear_ramp_screen(F(3), 300)[2] is False
