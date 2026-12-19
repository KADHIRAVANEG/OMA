import pytest

from oma.marker_clock import Stamp


def test_stamp_bounds_can_cross_clock_origin():
    assert (Stamp(1, 3).lo, Stamp(1, 3).hi) == (-2, 4)
    with pytest.raises(ValueError, match="integer microseconds"):
        Stamp(1, True)
