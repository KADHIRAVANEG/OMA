from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.optical_coupon import CouponObservation, OpticsSetup, verify_pair


def example():
    setup = OpticsSetup("route-family", 850000, "launch-1", "collector-1", "planes-1")
    short = CouponObservation(setup, "trace-a", 50, Bounds(1100, 1300))
    long = CouponObservation(setup, "trace-b", 150, Bounds(1400, 1600))
    return short, long


def test_pair_requires_one_scope_and_distinct_traces() -> None:
    short, long = example()
    verify_pair(short, long)
    with pytest.raises(ValueError, match="setup"):
        verify_pair(short, replace(long, setup=replace(long.setup, wavelength_pm=1310000)))
    with pytest.raises(ValueError, match="reuse"):
        verify_pair(short, replace(long, trace=short.trace))
    with pytest.raises(ValueError, match="order"):
        verify_pair(long, short)
