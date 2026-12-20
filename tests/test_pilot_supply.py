from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_supply import (
    AffineBound,
    Block,
    Leg,
    SupplyPlane,
    affine_what_if,
    contrast,
    mean_screen,
    midpoint_shift_us,
    worst_pair_screen,
)

PLANE = SupplyPlane("supply1", "meter1.element1", "epoch1", "rms-fixed")


def leg(i: int, v: int = 230000, p: int = 8000000) -> Leg:
    t = Bounds(10 * i, 10 * i + 2)
    return Leg(
        str(i), PLANE, t, Bounds(p, p), t, "export-" + str(i), Bounds(v, v), Bounds(50000, 50000)
    )


def test_coextensive_support_and_explicit_missing() -> None:
    first = leg(0)
    assert first.coextensive
    assert not replace(first, supply_evidence=None).coextensive
    assert not replace(first, supply_window_us=Bounds(0, 1)).coextensive
    with pytest.raises(ValueError, match="positive"):
        replace(first, mean_freq_mhz=Bounds(0, 50))
    with pytest.raises(ValueError, match="identity"):
        replace(PLANE, input_id="")


def block() -> Block:
    return Block("ABBA", ("0", "1", "2", "3"), (leg(0), leg(1), leg(2), leg(3)))


def test_bind_actual_chronological_roster_and_supply_exports() -> None:
    b = block()
    x, y, z, w = b.legs
    assert b.same_plane
    assert not replace(
        b, legs=(x, y, z, replace(w, plane=replace(PLANE, source="other")))
    ).same_plane
    with pytest.raises(ValueError, match="roster"):
        replace(b, legs=(y, x, z, w))
    with pytest.raises(ValueError, match="reused"):
        replace(b, legs=(x, y, z, replace(w, supply_evidence=y.supply_evidence)))
    with pytest.raises(ValueError, match="chronological"):
        replace(b, legs=(x, y, z, replace(w, power_window_us=Bounds(20, 21))))


def test_equal_midpoints_can_hide_a_supply_difference() -> None:
    assert midpoint_shift_us(block()) == 0
    x = (Bounds(230, 231), Bounds(234, 236), Bounds(234, 235), Bounds(229, 230))
    assert contrast("ABBA", x) == (Fraction(7, 2), 6)
    assert contrast("BAAB", x) == (-6, Fraction(-7, 2))


def test_window_mean_screen_withholds_partial_observation() -> None:
    b = block()
    x, y, z, w = b.legs
    assert mean_screen(b, "voltage", 0).status == "within"
    assert (
        mean_screen(
            replace(b, legs=(x, y, z, replace(w, mean_freq_mhz=None))), "frequency", 0
        ).status
        == "unknown"
    )
    assert (
        mean_screen(replace(b, legs=(x, leg(1, 234000), leg(2, 234000), w)), "voltage", 3999).status
        == "different"
    )
    altered = replace(y, mean_rms_mv=Bounds(230000, 230003))
    assert mean_screen(replace(b, legs=(x, altered, z, w)), "voltage", 1).status == "unresolved"
    assert (
        mean_screen(
            replace(b, legs=(x, replace(y, supply_window_us=Bounds(10, 11)), z, w)), "voltage", 1
        ).status
        == "unknown"
    )


def test_mean_cancellation_does_not_certify_cross_leg_comparability() -> None:
    b = replace(block(), legs=(leg(0), leg(1, 228000), leg(2, 232000), leg(3)))
    assert mean_screen(b, "voltage", 100).difference == (0, 0)
    assert worst_pair_screen(b, "voltage", 100).status == "different"
    assert worst_pair_screen(b, "voltage", 2000).difference == (2000, 2000)


def reversed_fixture() -> Block:
    return replace(
        block(),
        legs=(leg(0), leg(1, 234000, 8060000), leg(2, 234000, 8080000), leg(3, 230000, 8060000)),
    )


def test_common_affine_what_if_can_reverse_ranking_or_withhold_it() -> None:
    b = reversed_fixture()
    assert contrast(b.order, tuple(x.power_uw for x in b.legs)) == (40000, 40000)
    m = AffineBound(PLANE, "invented separate basis", Bounds(230000, 234000), Bounds(20000, 20000))
    assert affine_what_if(b, m, 0) == (-40000, -40000)
    assert affine_what_if(b, replace(m, slope_uw_per_v=Bounds(-20000, 20000)), 0) == (
        -40000,
        120000,
    )
    assert affine_what_if(b, replace(m, basis="export-0"), 0) is None
    assert affine_what_if(b, replace(m, domain_mv=Bounds(230000, 233999)), 0) is None
    x, y, z, w = b.legs
    shifted = replace(y, mean_freq_mhz=Bounds(50100, 50100))
    assert affine_what_if(replace(b, legs=(x, shifted, z, w)), m, 0) is None


def test_interval_what_if_against_direct_enumeration() -> None:
    ranges = ((230000, 230001), (230002, 230005), (230000, 230002), (230000, 230001))
    powers = (8000001, 8000004, 8000002, 8000003)
    a, b, c, d = tuple(
        replace(leg(i, p=p), mean_rms_mv=Bounds(*q))
        for i, (q, p) in enumerate(zip(ranges, powers, strict=True))
    )
    candidates = [(a, b, c, d), (a, b, c, replace(d, mean_rms_mv=Bounds(230004, 230005)))]
    for legs, order in product(candidates, ("ABBA", "BAAB")):
        bounds = [x.mean_rms_mv for x in legs]
        assert all(x is not None for x in bounds)
        volts = [range(x.lower, x.upper + 1) for x in bounds if x is not None]
        residuals = []
        for values, slope in product(product(*volts), range(-3, 5)):
            point = [
                Fraction(w) - Fraction((v - 230000) * slope, 1000)
                for w, v in zip(powers, values, strict=True)
            ]
            delta = sum(p if side == "B" else -p for side, p in zip(order, point, strict=True)) / 2
            residuals.append(delta)
        observed = Block(order, ("0", "1", "2", "3"), legs)
        model = AffineBound(PLANE, "synthetic oracle domain", Bounds(230000, 230005), Bounds(-3, 4))
        assert affine_what_if(observed, model, 0) == (min(residuals), max(residuals))
