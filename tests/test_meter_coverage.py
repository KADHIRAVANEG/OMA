"""Synthetic integrated meter-bin cases, not physical measurements."""

import pytest

from oma.meter_coverage import MeterInterval, find_gaps


def test_edge_and_interior_gaps_and_touching_bins():
    assert find_gaps(MeterInterval(0, 10), (MeterInterval(1, 3), MeterInterval(5, 9))) == (
        MeterInterval(0, 1),
        MeterInterval(3, 5),
        MeterInterval(9, 10),
    )
    assert find_gaps(MeterInterval(0, 10), (MeterInterval(0, 3), MeterInterval(3, 10))) == ()


def test_clip_point_overlap_and_out_of_order_are_rejected():
    with pytest.raises(ValueError, match="cannot prorate"):
        find_gaps(MeterInterval(1, 9), (MeterInterval(0, 9),))
    with pytest.raises(ValueError, match="start must precede"):
        MeterInterval(2, 2)
    for bins in (
        (MeterInterval(1, 5), MeterInterval(4, 6)),
        (MeterInterval(5, 8), MeterInterval(1, 4)),
    ):
        with pytest.raises(ValueError, match="overlap or are out of"):
            find_gaps(MeterInterval(0, 9), bins)
