"""Deterministic bounds on the observed loss-change contrast of two optical coupons."""

from dataclasses import dataclass

from oma.meter_aperture import Bounds
from oma.optical_coupon import CouponObservation


@dataclass(frozen=True)
class CouponChange:
    """The same identified coupon before and after one declared procedure."""

    coupon_id: str
    before: CouponObservation
    after: CouponObservation

    def __post_init__(self) -> None:
        if not self.coupon_id.strip():
            raise ValueError("coupon identity required")
        if self.before.setup != self.after.setup:
            raise ValueError("optical setup changed within a coupon")
        if self.before.trace == self.after.trace:
            raise ValueError("before and after need distinct traces")
        if max(self.before.length_mm.lower, self.after.length_mm.lower) > min(
            self.before.length_mm.upper, self.after.length_mm.upper
        ):
            raise ValueError("before and after coupon length bounds are disjoint")

    @property
    def change_mdb(self) -> Bounds:
        return _subtract(self.after.loss_mdb, self.before.loss_mdb)


@dataclass(frozen=True)
class Contrast:
    treated_change_mdb: Bounds
    control_change_mdb: Bounds
    excess_change_mdb: Bounds | None
    status: str


def _subtract(left: Bounds, right: Bounds) -> Bounds:
    return Bounds(left.lower - right.upper, left.upper - right.lower)


def compare(
    treated: CouponChange,
    control: CouponChange,
    *,
    handling_comparable: bool | None,
    allowance_mdb: int,
) -> Contrast:
    """Compare observed changes, not a causal or population estimate."""
    if type(allowance_mdb) is not int or allowance_mdb < 0:
        raise ValueError("loss allowance must be a nonnegative integer in mdB")
    if treated.coupon_id == control.coupon_id:
        raise ValueError("treated and control coupons must be distinct")
    observations = treated.before, treated.after, control.before, control.after
    if len({row.trace for row in observations}) != len(observations):
        raise ValueError("comparison cannot reuse traces")
    if treated.before.setup != control.before.setup:
        raise ValueError("treated and control optical setups must match")
    treated_delta, control_delta = treated.change_mdb, control.change_mdb
    if handling_comparable is not True:
        return Contrast(treated_delta, control_delta, None, "handling_unverified")
    # This is an absolute-loss comparison of matched-length coupons, not a
    # per-unit-length normalization. Incompatible observed lengths cannot
    # support it. Overlap alone does not prove matched geometry.
    if max(row.length_mm.lower for row in observations) > min(
        row.length_mm.upper for row in observations
    ):
        return Contrast(treated_delta, control_delta, None, "length_unmatched")
    excess = _subtract(treated_delta, control_delta)
    if excess.lower > allowance_mdb:
        status = "above_allowance"
    elif excess.upper <= allowance_mdb:
        status = "within_allowance"
    else:
        status = "unresolved"
    return Contrast(treated_delta, control_delta, excess, status)
