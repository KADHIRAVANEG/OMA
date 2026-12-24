"""Exact synthetic controls for time and delivered-rate weighted drift."""

from fractions import Fraction as F

import pytest

from oma.pilot_drift import US_PER_MINUTE, TimedWindow, counterbalanced_timing
from oma.pilot_energy_drift import ExactServiceWindow, energy_drift_factors


def observations(rates):
    order = ("copper", "fiber", "fiber", "copper", "fiber", "copper", "copper", "fiber")
    return tuple(
        ExactServiceWindow(
            TimedWindow(str(i), medium, (10 * i) * US_PER_MINUTE, (10 * i + 2) * US_PER_MINUTE),
            rate * 120,
            True,
        )
        for i, (medium, rate) in enumerate(zip(order, rates, strict=True))
    )


def test_equal_rate_balanced_block_cancels_shared_quadratic_drift():
    block = observations([800_000_000] * 8)
    factors = energy_drift_factors(block, origin_us=0, first="copper")
    assert (factors.offset, factors.linear, factors.quadratic) == (0, 0, 0)


def test_balanced_watts_does_not_cancel_energy_per_bit_drift():
    c, f = 800_000_000, 792_000_000
    block = observations([c, f, f, c, f, c, c, f])
    timing = counterbalanced_timing(tuple(o.window for o in block), origin_us=0, first="copper")
    assert timing.delta_minutes == timing.delta_minutes_squared == 0
    factors = energy_drift_factors(block, origin_us=0, first="copper")
    assert factors.offset == 10**9 * (F(1, f) - F(1, c))
    assert factors.linear == 36 * factors.offset
    assert factors.bound_pj_per_bit(
        offset_mw=100, linear_mw_per_min=0, quadratic_mw_per_min2=0
    ) == F(125, 99)


def test_same_arithmetic_mean_rate_still_not_enough_and_direct_integrals():
    low, high, c = 790_000_000, 810_000_000, 800_000_000
    block = observations([c, low, high, c, low, c, c, high])
    factors = energy_drift_factors(block, origin_us=0, first="copper")
    assert factors.offset > 0
    # Independent direct integral of a shared additive power polynomial.
    for a in (-100, 100):
        for b in (-2, 2):
            for q in (-F(1, 10), F(1, 10)):
                by_medium = {"copper": [], "fiber": []}
                for o in block:
                    start = F(o.window.start_us, US_PER_MINUTE)
                    stop = F(o.window.end_us, US_PER_MINUTE)
                    integral_mw_min = (
                        a * (stop - start)
                        + b * (stop**2 - start**2) / 2
                        + q * (stop**3 - start**3) / 3
                    )
                    by_medium[o.window.medium].append(
                        integral_mw_min * 60 * 10**9 / o.delivered_bits
                    )
                direct = (sum(by_medium["fiber"]) - sum(by_medium["copper"])) / 4
                assert direct == a * factors.offset + b * factors.linear + q * factors.quadratic
                assert abs(direct) <= factors.bound_pj_per_bit(
                    offset_mw=100, linear_mw_per_min=2, quadratic_mw_per_min2=F(1, 10)
                )


@pytest.mark.parametrize("bits,qualified", [(0, True), (True, True), (100, False), (100, 1)])
def test_unknown_or_unqualified_service_rejected(bits, qualified):
    with pytest.raises(ValueError):
        ExactServiceWindow(TimedWindow("x", "copper", 0, 100), bits, qualified)


def test_incomplete_block_rejected():
    with pytest.raises(ValueError):
        energy_drift_factors(observations([800_000_000] * 8)[:-1], origin_us=0, first="copper")
