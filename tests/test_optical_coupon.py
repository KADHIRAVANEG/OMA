from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from oma.meter_aperture import Bounds
from oma.optical_coupon import (
    CouplingContrast,
    CouponObservation,
    OpticsSetup,
    intermediate_check,
    interpret,
    minimum_spacing_mm,
    propagation_contrast,
    slope,
    verify_pair,
)


def example():
    setup = OpticsSetup("route-family", 850000, "launch-1", "collector-1", "planes-1")
    short = CouponObservation(setup, "trace-a", Bounds(50, 50), Bounds(1100, 1300))
    long = CouponObservation(setup, "trace-b", Bounds(150, 150), Bounds(1400, 1600))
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


def test_uncertain_length_spacing_preserves_signed_interval_extremes() -> None:
    a, b = example()
    coupling = CouplingContrast(a.trace, b.trace, "fixture control", Bounds(-150, 150))
    assert slope(a, b, coupling) == (Fraction(-1, 2), Fraction(13, 2))
    aa, bb = replace(a, length_mm=Bounds(48, 52)), replace(b, length_mm=Bounds(149, 153))
    assert slope(aa, bb, coupling) == (Fraction(-50, 97), Fraction(650, 97))
    assert slope(a, b, None) is None
    with pytest.raises(ValueError, match="order"):
        slope(a, replace(b, length_mm=Bounds(50, 150)), coupling)


def test_intersection_with_passivity_does_not_manufacture_evidence() -> None:
    signed = (Fraction(-1, 2), Fraction(13, 2))
    decision = interpret(signed, assume_passive_slope=True)
    assert decision.raw_mdb_per_mm == signed
    assert decision.restricted_mdb_per_mm == (0, Fraction(13, 2))
    assert decision.status == "positive_not_established"
    assert interpret(None, assume_passive_slope=True).status == "unavailable"
    contrary = interpret((Fraction(-2), Fraction(-1)), assume_passive_slope=True)
    assert contrary.restricted_mdb_per_mm is None
    assert contrary.status == "contradicts_nonnegative_model"
    assert (
        interpret((Fraction(0), Fraction(1)), assume_passive_slope=True).status
        == "positive_not_established"
    )


def test_spacing_rounds_up_for_a_declared_loss_precision() -> None:
    assert minimum_spacing_mm((100, 100), 150, Fraction(2)) == 175
    assert minimum_spacing_mm((100, 100), 151, Fraction(2)) == 176
    assert minimum_spacing_mm((0, 0), 0, Fraction(1)) == 1
    with pytest.raises(ValueError, match="precision"):
        minimum_spacing_mm((100, 100), 150, Fraction(0))


def test_intermediate_coupon_uses_one_shared_short_reading() -> None:
    a, b = example()
    h = CouponObservation(a.setup, "holdout", Bounds(100, 100), Bounds(1350, 1350))
    ba = CouplingContrast(a.trace, b.trace, "control-ab", Bounds(0, 0))
    ha = CouplingContrast(a.trace, h.trace, "control-ah", Bounds(0, 0))
    # Shared short response has weight -(1-t) = -1/2, not two independent copies.
    assert intermediate_check(a, h, b, ba, ha, 100).residual_mdb == (-100, 100)
    assert intermediate_check(a, h, b, ba, ha, 100).status == "within_tolerance"
    assert intermediate_check(a, h, b, ba, ha, 99).status == "unresolved"
    larger = replace(h, loss_mdb=Bounds(1560, 1560))
    assert intermediate_check(a, larger, b, ba, ha, 100).status == "outside_tolerance"
    assert intermediate_check(a, h, b, ba, None, 100).status == "unavailable"
    uncertain = replace(h, length_mm=Bounds(99, 101))
    assert intermediate_check(a, uncertain, b, ba, ha, 100).status == "unavailable"


def test_small_full_enumeration_matches_slope_and_residual_bounds() -> None:
    a, b = example()
    a = replace(a, length_mm=Bounds(1, 2), loss_mdb=Bounds(2, 4))
    b = replace(b, length_mm=Bounds(5, 7), loss_mdb=Bounds(3, 6))
    ba = CouplingContrast(a.trace, b.trace, "control", Bounds(-2, 2))

    def grid(*bounds: Bounds):
        return product(*(range(x.lower, x.upper + 1) for x in bounds))

    direct = [
        Fraction(l2 - l1 - c, d2 - d1)
        for l1, l2, c, d1, d2 in grid(
            a.loss_mdb, b.loss_mdb, ba.contrast_mdb, a.length_mm, b.length_mm
        )
    ]
    assert slope(a, b, ba) == (min(direct), max(direct))
    a = replace(a, length_mm=Bounds(1, 1))
    b = replace(b, length_mm=Bounds(5, 5))
    h = CouponObservation(a.setup, "middle", Bounds(2, 2), Bounds(3, 5))
    ha = CouplingContrast(a.trace, h.trace, "control-middle", Bounds(-1, 2))
    residuals = [
        Fraction(hh - aa - cc_ha) - Fraction(bb - aa - cc_ba, 4)
        for aa, hh, bb, cc_ha, cc_ba in grid(
            a.loss_mdb, h.loss_mdb, b.loss_mdb, ha.contrast_mdb, ba.contrast_mdb
        )
    ]
    observed = intermediate_check(a, h, b, ba, ha, 0).residual_mdb
    assert observed == (min(residuals), max(residuals))
