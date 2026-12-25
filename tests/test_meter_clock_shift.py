from fractions import Fraction as F

import pytest

from oma.meter_aperture import Bounds
from oma.meter_clock_shift import PowerBand, ShiftArm, shift_contrast
from oma.meter_coverage import MeterInterval as Span


def _arm(leading: F, trailing: F, energy: F, bits: int = 480_000_000_000) -> ShiftArm:
    middle = (energy - 2 * (leading + trailing)) / 596
    return ShiftArm(
        Span(0, 600_000_000),
        bits,
        (
            PowerBand(Span(-2_000_000, 2_000_000), leading),
            PowerBand(Span(2_000_000, 598_000_000), middle),
            PowerBand(Span(598_000_000, 602_000_000), trailing),
        ),
    )


def test_shared_offset_changes_only_conditional_timing_screen() -> None:
    c = _arm(F(7), F(9), F(4800))
    f = _arm(F("6.2"), F("8.2"), F(4318))
    result = shift_contrast(c, f, Bounds(-2_000_000, 2_000_000))
    assert result.independent_j == (F("-9.6"), F("5.6"))
    assert result.shared_j == (F("-2.4"), F("-1.6"))
    swapped = _arm(F("8.2"), F("6.2"), F(4318))
    negative = shift_contrast(c, swapped, Bounds(-2_000_000, 2_000_000))
    assert negative.shared_j == negative.independent_j == result.independent_j


def _direct(arm: ShiftArm, shift: int) -> F:
    start, end = arm.accepted.start_us + shift, arm.accepted.end_us + shift
    return (
        sum(
            (
                b.watts * max(0, min(end, b.support.end_us) - max(start, b.support.start_us))
                for b in arm.bands
            ),
            F(0),
        )
        / 1_000_000
    )


def test_interior_breakpoints_and_unequal_bit_counts_against_direct_integrals() -> None:
    # Small integer grid captures every breakpoint; compare the full Cartesian
    # product for independent offsets, and matched offsets for shared.
    c = ShiftArm(
        Span(0, 9),
        10,
        tuple(
            PowerBand(Span(a, b), F(p))
            for a, b, p in ((-3, -1, 3), (-1, 2, 8), (2, 8, 5), (8, 12, 1))
        ),
    )
    f = ShiftArm(
        Span(20, 29),
        8,
        tuple(
            PowerBand(Span(a, b), F(p))
            for a, b, p in ((17, 19, 1), (19, 22, 6), (22, 27, 3), (27, 32, 1))
        ),
    )
    ratio = F(4, 5)
    shifts = range(-3, 4)
    factor = ratio * F(8, 10)
    common = [_direct(f, s) - factor * _direct(c, s) for s in shifts]
    separate = [_direct(f, s) - factor * _direct(c, t) for s in shifts for t in shifts]
    result = shift_contrast(c, f, Bounds(-3, 3), fiber_ratio_limit=ratio)
    assert result.shared_j == (min(common), max(common))
    assert result.independent_j == (min(separate), max(separate))
    assert min(common) < min(common[0], common[-1]) or max(common) > max(common[0], common[-1])


def test_exact_threshold_zero_and_nonzero_offset_bounds() -> None:
    c = _arm(F(8), F(8), F(4800))
    f = _arm(F("7.2"), F("7.2"), F(4320))
    assert shift_contrast(c, f, Bounds(1, 2)).shared_j == (F(0), F(0))


def test_no_inference_from_missing_support_or_ambiguous_bands() -> None:
    c = _arm(F(7), F(9), F(4800))
    with pytest.raises(ValueError, match="lacks support"):
        shift_contrast(c, c, Bounds(-2_000_001, 2_000_000))
    for start in (1, -1):
        with pytest.raises(ValueError, match="contiguous"):
            ShiftArm(
                Span(0, 2),
                1,
                (PowerBand(Span(-2, 0), F(1)), PowerBand(Span(start, 4), F(1))),
            )
    with pytest.raises(ValueError, match="positive exact"):
        ShiftArm(c.accepted, 0, c.bands)
    with pytest.raises(ValueError, match="nonnegative"):
        PowerBand(Span(0, 1), F(-1))
    with pytest.raises(ValueError, match="ratio limit"):
        shift_contrast(c, c, Bounds(0, 0), fiber_ratio_limit=F(11, 10))

    zero = ShiftArm(Span(0, 1), 1, (PowerBand(Span(0, 1), F(0)),))
    with pytest.raises(ValueError, match="positive copper baseline"):
        shift_contrast(zero, zero, Bounds(0, 0))
