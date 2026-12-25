"""Synthetic geometry-confounding controls, not measured optical coupons."""

from fractions import Fraction
from itertools import product

from oma.meter_aperture import Bounds
from oma.optical_coupon import (
    CouplingContrast,
    CouponObservation,
    OpticsSetup,
    intermediate_check,
    slope,
)

# All values in mm and mdB; 8 mdB/mm is 0.08 dB/cm.
_SETUP = OpticsSetup("synthetic declared route family", 850000, "toy", "toy", "toy")


def _obs(length: int, bends: int, name: str) -> CouponObservation:
    loss = 2000 + 8 * length + 600 * bends
    return CouponObservation(_SETUP, name, Bounds(length, length), Bounds(loss, loss))


def _same_coupling(a: CouponObservation, b: CouponObservation) -> CouplingContrast:
    return CouplingContrast(a.trace, b.trace, "invented identical coupling", Bounds(0, 0))


def test_diagonal_geometry_perfect_holdout_can_bias_propagation_slope() -> None:
    a, h, b = _obs(50, 0, "a"), _obs(150, 1, "h"), _obs(250, 2, "b")
    raw = slope(a, b, _same_coupling(a, b))
    assert raw == (Fraction(14), Fraction(14))
    # The existing affine holdout is exactly satisfied although the geometry
    # declarations hide a confound. It is not a proof of coefficient identity.
    decision = intermediate_check(a, h, b, _same_coupling(a, b), _same_coupling(a, h), 0)
    assert decision.residual_mdb == (0, 0)
    assert decision.status == "within_tolerance"
    assert (Fraction(14, 8) - 1) * 100 == 75
    assert 1700 + 14 * 150 - _obs(150, 0, "straight").loss_mdb.lower == 600


def test_crossed_geometry_separates_length_and_bend_in_toy() -> None:
    a, b, c, d = (
        _obs(50, 0, "short-straight"),
        _obs(150, 0, "long-straight"),
        _obs(50, 1, "short-bent"),
        _obs(150, 1, "long-bent"),
    )
    assert slope(a, b, _same_coupling(a, b)) == (8, 8)
    assert slope(c, d, _same_coupling(c, d)) == (8, 8)
    short_bend = c.loss_mdb.lower - a.loss_mdb.lower
    long_bend = d.loss_mdb.lower - b.loss_mdb.lower
    assert (short_bend, long_bend, long_bend - short_bend) == (600, 600, 0)


def test_negative_geometry_interaction_survives_bounded_readings() -> None:
    # Long bent cell perturbed from 3800 to 4100 mdB. Independent rectangular
    # bounds here are invented, not distributional or calibrated uncertainty.
    readings = (2400, 3200, 3000, 4100)
    contrasts = [
        d - b - c + a for a, b, c, d in product(*((loss - 50, loss + 50) for loss in readings))
    ]
    assert (min(contrasts), max(contrasts)) == (100, 500)
