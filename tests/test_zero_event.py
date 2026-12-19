from fractions import Fraction as F

import pytest

from oma.zero_event import excludes_target, minimum_units, upper_bound_ppm


@pytest.mark.parametrize(("target", "expected"), [(F(".05"), 59), (F(".01"), 299)])
def test_minimum_units_separates_neighboring_designs(target, expected):
    assert minimum_units(target, F(".05")) == expected
    assert not excludes_target(expected - 1, target, F(".05"))
    assert excludes_target(expected, target, F(".05"))


def test_inclusive_tail_at_the_exact_cut_boundary():
    assert excludes_target(2, F(1, 2), F(1, 4))
    assert not excludes_target(2, F(1, 2), F(249, 1000))


def test_rounded_bound_is_smallest_conservative_grid_point():
    for n in (1, 2, 3, 10, 59, 299):
        p = upper_bound_ppm(n, F(".05"))
        assert excludes_target(n, F(p, 1_000_000), F(".05"))
        assert not excludes_target(n, F(p - 1, 1_000_000), F(".05"))
    assert upper_bound_ppm(3, F(".05")) == 631_597


def test_unattainable_target_is_not_reported_as_maximum_success():
    assert minimum_units(F(1, 100_000), F(".05")) is None
