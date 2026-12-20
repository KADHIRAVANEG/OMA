from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_load import (
    Observation,
    Setup,
    check,
    check_roster,
    interior_weight,
    prediction,
    same_run,
)

SETUP = Setup(
    "fiber pair 1", "1G fixed", "pacing A", "fixed split", "both switch inputs", "epoch 1"
)


def point(i: int, rate: Bounds, power: Bounds) -> Observation:
    return Observation(str(i), SETUP, Bounds(10 * i, 10 * i + 5), rate, power, True)


def test_contract() -> None:
    valid = point(0, Bounds(0, 0), Bounds(7, 8))
    with pytest.raises(ValueError, match="labels"):
        replace(SETUP, pacing=" ")
    with pytest.raises(ValueError, match="qualification"):
        replace(valid, capture="")
    with pytest.raises(ValueError, match="nonnegative"):
        replace(valid, rate_bps=Bounds(-1, 0))
    with pytest.raises(ValueError, match="duration"):
        replace(valid, window_us=Bounds(3, 3))


def test_capture_scope_and_nonreuse() -> None:
    left, right = (point(i, Bounds(i, i), Bounds(8, 8)) for i in range(2))
    assert same_run(left, right)
    assert not same_run(left, left)
    assert not same_run(left, replace(right, window_us=Bounds(4, 7)))
    assert not same_run(left, replace(right, qualified=False))
    assert not same_run(left, replace(right, setup=replace(SETUP, traffic_mix="different")))
    assert same_run(left, replace(right, window_us=Bounds(5, 7)))


def test_rate_uncertainty_changes_the_weight() -> None:
    assert interior_weight(Bounds(10, 20), Bounds(30, 40), Bounds(60, 80)) == (
        Fraction(1, 6),
        Fraction(3, 5),
    )
    assert interior_weight(Bounds(10, 30), Bounds(30, 40), Bounds(60, 80)) is None


def test_prediction_supports_decreasing_power() -> None:
    low = point(0, Bounds(0, 0), Bounds(20, 25))
    high = point(1, Bounds(100, 100), Bounds(5, 10))
    mid = point(2, Bounds(20, 40), Bounds(0, 0))
    assert prediction(low, mid, high) == (14, 22)
    assert prediction(low, replace(mid, rate_bps=Bounds(99, 101)), high) is None


def test_closed_tolerance_and_ambiguous_residual() -> None:
    low = point(0, Bounds(0, 0), Bounds(100, 100))
    high = point(1, Bounds(100, 100), Bounds(200, 200))
    mid = point(2, Bounds(50, 50), Bounds(160, 160))
    assert check(low, mid, high, 10).classification == "within_tolerance"
    assert (
        check(low, replace(mid, power_uw=Bounds(160, 161)), high, 10).classification == "unresolved"
    )
    assert (
        check(low, replace(mid, power_uw=Bounds(161, 163)), high, 10).classification
        == "inconsistent"
    )
    assert (
        check(low, replace(mid, power_uw=Bounds(135, 139)), high, 10).classification
        == "inconsistent"
    )
    assert check(low, replace(mid, qualified=False), high, 10).residual_uw is None
    with pytest.raises(ValueError, match="tolerance"):
        check(low, mid, high, -1)


def test_roster_never_drops_a_missing_or_reused_holdout() -> None:
    low = point(0, Bounds(0, 0), Bounds(100, 100))
    high = point(1, Bounds(100, 100), Bounds(200, 200))
    mid = point(2, Bounds(50, 50), Bounds(150, 150))
    outcome = check_roster(low, high, ("3", "2"), (mid,), 0)
    assert list(outcome) == ["3", "2"]
    assert outcome["3"].classification == "not_qualified"
    assert outcome["2"].classification == "within_tolerance"
    with pytest.raises(ValueError, match="roster"):
        check_roster(low, high, ("0", "2"), (mid,), 0)
    with pytest.raises(ValueError, match="roster"):
        check_roster(low, high, ("3",), (mid,), 0)
    with pytest.raises(ValueError, match="reused capture time"):
        check_roster(low, high, ("2", "3"), (mid, replace(mid, capture="3")), 0)


def test_interpolation_against_exhaustive_direct_values() -> None:
    def values(lower: int, upper: int) -> range:
        return range(lower, upper + 1)

    for a, b, c, d in product(range(3), repeat=4):
        low = point(0, Bounds(0, a), Bounds(8, 8 + b))
        mid = point(1, Bounds(3, 3 + c), Bounds(9, 11))
        high = point(2, Bounds(6, 8), Bounds(7, 7 + d))
        predictions = [
            Fraction(p * (z - y) + q * (y - x), z - x)
            for x, y, z, p, q in product(
                values(0, a), values(3, 3 + c), values(6, 8), values(8, 8 + b), values(7, 7 + d)
            )
        ]
        pred = prediction(low, mid, high)
        assert pred == (min(predictions), max(predictions))
        result = check(low, mid, high, 1)
        residuals = [m - v for m, v in product(range(9, 12), predictions)]
        assert result.residual_uw == (min(residuals), max(residuals))
