"""Independent current balance controls for the A5 tap measurement."""

from fractions import Fraction as F
from itertools import product

import pytest

from oma.a1_sense_current import example, tap_residual_a, within_budget


def test_tolerance_alone_cannot_resolve_proposed_total_leakage():
    r = example()
    initial = r["nominal_resistor_tolerance_only_a"]
    assert float(initial[0] * 10**9) == pytest.approx(-62.18944341)
    assert float(initial[1] * 10**9) == pytest.approx(62.18944341)
    assert not r["initial_clears_50na_budget"]
    tighter = r["hypothetical_calibrated_resistance_and_voltage_a"]
    assert float(tighter[0] * 10**9) == pytest.approx(-13.39883052)
    assert float(tighter[1] * 10**9) == pytest.approx(13.39821978)
    assert r["calibrated_clears_50na_budget"]
    assert not r["hardware_validated"]


def test_independent_node_solution_and_bounded_probe_correction():
    # Solve node voltage from an injected residual + a probe shunt.
    top = (F(347130), F(348870))
    bottom = (F(40099), F(40301))
    probe = (F(9950000), F(10050000))
    source = F("4.85")
    actual = F(".00000003")
    tap_values = []
    for t, b, p in product(top, bottom, probe):
        tap = (source / t - actual) / (1 / t + 1 / b + 1 / p)
        tap_values.append(tap)
    tap = (min(tap_values), max(tap_values))
    probe_draw = (tap[0] / probe[1], tap[1] / probe[0])
    estimate = tap_residual_a(
        rail_v=(source, source),
        tap_v=tap,
        top_ohm=top,
        bottom_ohm=bottom,
        explicitly_bounded_probe_a=probe_draw,
    )
    assert estimate[0] <= actual <= estimate[1]
    assert not within_budget(estimate, absolute_max_a=F(".00000005"))


def test_budget_not_midpoint():
    assert within_budget((F("-0.00000005"), F("0.00000005")), absolute_max_a=F(".00000005"))
    assert not within_budget((F("-.00000001"), F(".00000006")), absolute_max_a=F(".00000005"))
    with pytest.raises(ValueError):
        tap_residual_a(
            rail_v=(F(1), F(1)),
            tap_v=(F(2), F(2)),
            top_ohm=(F(1), F(1)),
            bottom_ohm=(F(1), F(1)),
            explicitly_bounded_probe_a=(F(0), F(0)),
        )
