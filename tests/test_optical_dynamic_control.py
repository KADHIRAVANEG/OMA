"""Synthetic counterexample to inferring sampled separation from steady loss."""

from fractions import Fraction as F
from itertools import product
from math import log10

from oma.optical_channel import Allowance, ChannelScope, Direction, Route
from oma.optical_window import Rail, Receiver


def test_scalar_power_screen_cannot_rank_sampled_separation() -> None:
    # Ideal linear intensity samples, nonnegative taps, no noise or equalizer.
    # Power gain is a+b for steady ones; a is the current-symbol tap.
    taps = [(F(1, 4), F(0)), (F(1, 8), F(1, 8)), (F(1, 8), F(0))]
    declared_loss = [Rail(6, F(61, 10)), Rail(6, F(61, 10)), Rail(9, F(91, 10))]
    scope = ChannelScope("toy optics", "binary toy", "toy guide", "ends", "toy setup")
    length = Rail(F(1, 10), F(1, 10))
    allowance = Allowance(scope, length, 10, "invented channel limit")
    rx = Receiver(Rail(-10, -10), Rail(0, 0))
    gains, separations = [], []
    for i, (a, b) in enumerate(taps):
        loss = declared_loss[i]
        # Verify that the declared rational dB enclosure contains the
        # calculated loss; the separation calculation is entirely exact.
        gain = a + b
        assert float(loss.lo) < -10 * log10(float(gain)) < float(loss.hi)
        route = Route(scope, length, loss, f"synthetic route {i}")
        result = Direction(Rail(0, 0), rx, route, allowance).evaluate()
        assert result.overall == "within_declared_bounds"
        # Exhaust all four actual previous/current symbol combinations.
        zero, one = [], []
        for prior, current in product((0, 1), repeat=2):
            (one if current else zero).append(a * current + b * prior)
        gains.append(gain)
        separations.append(min(one) - max(zero))

    assert gains == [F(1, 4), F(1, 4), F(1, 8)]
    assert separations == [F(1, 4), F(0), F(1, 8)]


def test_equal_isolated_leak_power_does_not_fix_detected_power() -> None:
    # Constructed normalized fields, not a calibrated channel or error model.
    desired = F(1)
    leak = F(1, 10)
    alone_ratio = leak**2 / desired**2
    assert alone_ratio == F(1, 100)
    assert 10 * log10(float(alone_ratio)) == -20
    # Real aligned/opposed fields are the analytic coherent extrema;
    # orthogonal quadrature has zero cross term, as does the averaged case.
    low = (desired - leak) ** 2
    high = (desired + leak) ** 2
    zero_cross = desired**2 + leak**2
    assert (low, zero_cross, high) == (F(81, 100), F(101, 100), F(121, 100))
    assert round(10 * log10(float(low)), 3) == -0.915
    assert round(10 * log10(float(high)), 3) == 0.828
