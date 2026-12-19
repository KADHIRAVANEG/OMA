import pytest

from oma.marker_clock import Stamp, offset_bounds


def test_stamp_bounds_can_cross_clock_origin():
    assert (Stamp(1, 3).lo, Stamp(1, 3).hi) == (-2, 4)
    with pytest.raises(ValueError, match="integer microseconds"):
        Stamp(1, True)


def test_asymmetric_paths_need_not_share_midpoint():
    assert offset_bounds(*map(Stamp, (1000, 1008, 1012, 1019))) == (-8, 7)
    assert offset_bounds(*(Stamp(t, 1) for t in (1000, 1008, 1012, 1019))) == (-10, 9)


def test_local_order_is_enforced_even_with_uncertain_stamps():
    assert offset_bounds(Stamp(0), Stamp(11, 3), Stamp(9), Stamp(20)) == (-9, 11)
    assert offset_bounds(*map(Stamp, (0, 11, 9, 20))) is None
    assert offset_bounds(*map(Stamp, (6, 5, 5, 4))) is None
