from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.optical_coupon import (
    CouplingContrast,
    CouponObservation,
    OpticsSetup,
    propagation_contrast,
    verify_pair,
)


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


def test_uncorroborated_coupling_is_not_treated_as_zero() -> None:
    a, b = example()
    assert propagation_contrast(a, b, None) is None
    bias = CouplingContrast(a.trace, b.trace, "fixture qualification", Bounds(-150, 150))
    assert propagation_contrast(a, b, bias) == Bounds(-50, 650)
    assert propagation_contrast(a, b, replace(bias, contrast_mdb=Bounds(20, 50))) == Bounds(50, 480)
    with pytest.raises(ValueError, match="ordered coupon"):
        propagation_contrast(a, b, replace(bias, short_trace=b.trace))
    with pytest.raises(ValueError, match="separately justified"):
        propagation_contrast(a, b, replace(bias, basis=b.trace))
