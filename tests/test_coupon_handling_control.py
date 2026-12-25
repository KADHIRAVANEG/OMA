"""All losses and coupon identities here are invented."""

from dataclasses import replace
from itertools import product

import pytest

from oma.coupon_handling_control import CouponChange, compare
from oma.meter_aperture import Bounds
from oma.optical_coupon import CouponObservation, OpticsSetup

SETUP = OpticsSetup("multimode fixture", 850_000, "fixed launch", "fixed collection", "ends")


def sample(trace: str, lo: int, hi: int) -> CouponObservation:
    return CouponObservation(SETUP, trace, Bounds(50, 50), Bounds(lo, hi))


TREATED = CouponChange("treated", sample("t0", 1000, 1000), sample("t1", 1260, 1340))
CONTROL = CouponChange("control", sample("c0", 1050, 1050), sample("c1", 1260, 1340))


def test_control_and_uncertainty_remove_apparent_clear_excess() -> None:
    result = compare(TREATED, CONTROL, handling_comparable=True, allowance_mdb=0)
    assert result.treated_change_mdb == Bounds(260, 340)
    assert result.control_change_mdb == Bounds(210, 290)
    corners = [
        t1 - t0 - c1 + c0
        for t0, t1, c0, c1 in product((1000,), (1260, 1340), (1050,), (1260, 1340))
    ]
    assert result.excess_change_mdb == Bounds(min(corners), max(corners)) == Bounds(-30, 130)
    assert result.status == "unresolved"


@pytest.mark.parametrize("allowance, expected", [(9, "above_allowance"), (10, "within_allowance")])
def test_exact_allowance_equality(allowance: int, expected: str) -> None:
    treated = CouponChange("t", sample("t0", 1000, 1000), sample("t1", 1010, 1010))
    control = CouponChange("c", sample("c0", 1050, 1050), sample("c1", 1050, 1050))
    assert (
        compare(treated, control, handling_comparable=True, allowance_mdb=allowance).status
        == expected
    )


@pytest.mark.parametrize("witness", [False, None])
def test_missing_handling_does_not_assume_zero_control_change(witness: bool | None) -> None:
    result = compare(TREATED, CONTROL, handling_comparable=witness, allowance_mdb=0)
    assert result.excess_change_mdb is None
    assert result.control_change_mdb == Bounds(210, 290)


@pytest.mark.parametrize(
    "control",
    [
        replace(CONTROL, coupon_id=TREATED.coupon_id),
        replace(CONTROL, before=replace(CONTROL.before, trace="t1")),
        CouponChange(
            "control",
            replace(CONTROL.before, setup=replace(SETUP, reference_planes="other")),
            replace(CONTROL.after, setup=replace(SETUP, reference_planes="other")),
        ),
    ],
)
def test_reused_coupon_trace_or_different_planes_rejected(control: CouponChange) -> None:
    with pytest.raises(ValueError):
        compare(TREATED, control, handling_comparable=True, allowance_mdb=0)


def test_shortened_treated_coupon_cannot_mask_stress_loss() -> None:
    before = replace(sample("t0", 3000, 3000), length_mm=Bounds(100, 100))
    after = replace(sample("t1", 2900, 2900), length_mm=Bounds(50, 50))
    with pytest.raises(ValueError, match="length bounds are disjoint"):
        CouponChange("treated", before, after)


def test_treatment_control_need_common_admissible_length() -> None:
    def varied(change: CouponChange, first: Bounds, second: Bounds) -> CouponChange:
        return replace(
            change,
            before=replace(change.before, length_mm=first),
            after=replace(change.after, length_mm=second),
        )

    treated = varied(TREATED, Bounds(49, 51), Bounds(50, 52))
    control = varied(CONTROL, Bounds(51, 53), Bounds(52, 54))
    result = compare(treated, control, handling_comparable=True, allowance_mdb=0)
    assert result.status == "length_unmatched"
    assert result.excess_change_mdb is None
    assert result.treated_change_mdb == Bounds(260, 340)
    assert result.control_change_mdb == Bounds(210, 290)
    # At a common endpoint the length bounds are compatible, not a proof
    # that the actual geometries or handling were identical.
    control = varied(CONTROL, Bounds(50, 52), Bounds(51, 53))
    result = compare(treated, control, handling_comparable=True, allowance_mdb=0)
    assert result.status == "unresolved"
    assert result.excess_change_mdb == Bounds(-30, 130)
