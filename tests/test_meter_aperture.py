from fractions import Fraction
from itertools import product

import pytest

from oma.meter_aperture import (
    Aperture,
    Bounds,
    Span,
    allocate_energy,
    coverage,
    full_window_energy,
    full_window_mean_uw,
    intersection,
)


def test_half_open_geometry_retains_signed_clock_coordinates():
    assert intersection(Span(-5, 5), Span(0, 8)) == Span(0, 5)
    assert intersection(Span(-5, 5), Span(5, 8)) is None
    assert Span(-5, 5).duration_us == 10
    with pytest.raises(ValueError, match="start must precede end"):
        Span(5, 5)
    with pytest.raises(ValueError, match="timestamps must be integer"):
        Span(False, 1)


def test_signed_envelope_and_infeasible_observation():
    assert allocate_energy(Bounds(60, 60), 10, 4, Bounds(0, 10)) == Bounds(0, 40)
    assert allocate_energy(Bounds(60, 60), 10, 8, Bounds(0, 10)) == Bounds(40, 60)
    assert allocate_energy(Bounds(-10, -10), 10, 5, Bounds(-3, 2)) == Bounds(-15, 5)
    with pytest.raises(ValueError, match="conflicts"):
        allocate_energy(Bounds(101, 101), 10, 4, Bounds(0, 10))
    with pytest.raises(ValueError, match="durations"):
        allocate_energy(Bounds(0, 0), 10, 11, Bounds(0, 10))


def test_aperture_witness_does_not_extend_to_polling_tails():
    row = Aperture("row-1", "meter/ch1/run1/clock1", Span(20, 100), Bounds(480, 480), Bounds(0, 10))
    assert row.within(Span(0, 120)) == (Span(20, 100), Bounds(480, 480))
    assert row.within(Span(40, 110)) == (Span(40, 100), Bounds(280, 480))
    assert row.within(Span(100, 120)) is None
    with pytest.raises(ValueError, match="required"):
        Aperture(" ", row.scope, row.span, row.energy_pj, row.power_uw)


def test_coverage_keeps_omitted_tails_and_interior_gaps():
    first = Aperture("a", "run", Span(1, 3), Bounds(8, 10), Bounds(0, 10))
    second = Aperture("b", "run", Span(5, 6), Bounds(5, 7), Bounds(0, 10))
    result = coverage(Span(0, 7), "run", (second, first))
    assert result.observed_pj == Bounds(13, 17)
    assert result.uncovered == (Span(0, 1), Span(3, 5), Span(6, 7))


def test_coverage_rejects_duplicate_overlap_and_foreign_scope():
    row = Aperture("a", "run", Span(1, 4), Bounds(0, 10), Bounds(0, 10))
    overlap = Aperture("b", "run", Span(3, 5), Bounds(0, 10), Bounds(0, 10))
    with pytest.raises(ValueError, match="duplicate"):
        coverage(Span(0, 6), "run", (row, row))
    with pytest.raises(ValueError, match="overlapping"):
        coverage(Span(0, 6), "run", (row, overlap))
    with pytest.raises(ValueError, match="scope"):
        coverage(Span(0, 6), "other", (row,))


def test_unknown_gaps_withhold_total_and_signed_gap_envelope_is_separate():
    row = Aperture("a", "run", Span(1, 3), Bounds(8, 10), Bounds(0, 10))
    result = coverage(Span(0, 4), "run", (row,))
    assert full_window_energy(result) is None
    assert full_window_energy(result, Bounds(-2, 11)) == Bounds(4, 32)
    assert full_window_energy(coverage(row.span, "run", (row,))) == Bounds(8, 10)
    empty = coverage(Span(0, 4), "run", ())
    assert full_window_energy(empty) is None
    assert full_window_energy(empty, Bounds(0, 3)) == Bounds(0, 12)


def test_window_mean_is_exact_and_uses_the_full_accepted_window():
    row = Aperture("a", "run", Span(1, 3), Bounds(8, 10), Bounds(0, 10))
    result = coverage(Span(0, 3), "run", (row,))
    assert full_window_mean_uw(result) is None
    assert full_window_mean_uw(result, Bounds(1, 3)) == (Fraction(3), Fraction(13, 3))


def test_integer_oracle_exhausts_signed_profiles_and_all_overlap_lengths():
    # Enumerate tiny piecewise-constant waveforms, not the analytical formula.
    for count in range(1, 6):
        profiles = list(product((-2, -1, 0, 1, 2), repeat=count))
        for kept in range(count + 1):
            samples = [(sum(profile), sum(profile[:kept])) for profile in profiles]
            for total_low in range(-2 * count, 2 * count + 1):
                for total_high in range(total_low, min(total_low + 2, 2 * count) + 1):
                    values = [inner for total, inner in samples if total_low <= total <= total_high]
                    assert allocate_energy(
                        Bounds(total_low, total_high), count, kept, Bounds(-2, 2)
                    ) == Bounds(min(values), max(values))
