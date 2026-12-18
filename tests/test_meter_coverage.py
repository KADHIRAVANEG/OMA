"""Synthetic integrated meter-bin cases, not physical measurements."""

import pytest

from oma.meter_coverage import (
    EnergyBin,
    MeterInterval,
    assess_coverage,
    find_gaps,
    total_energy,
    total_energy_by_gap,
)
from oma.paired_link import IntegerBounds


def test_edge_and_interior_gaps_and_touching_bins():
    assert find_gaps(MeterInterval(0, 10), (MeterInterval(1, 3), MeterInterval(5, 9))) == (
        MeterInterval(0, 1),
        MeterInterval(3, 5),
        MeterInterval(9, 10),
    )
    assert find_gaps(MeterInterval(0, 10), (MeterInterval(0, 3), MeterInterval(3, 10))) == ()


def test_clip_point_overlap_and_out_of_order_are_rejected():
    with pytest.raises(ValueError, match="cannot prorate"):
        find_gaps(MeterInterval(1, 9), (MeterInterval(0, 9),))
    with pytest.raises(ValueError, match="start must precede"):
        MeterInterval(2, 2)
    for bins in (
        (MeterInterval(1, 5), MeterInterval(4, 6)),
        (MeterInterval(5, 8), MeterInterval(1, 4)),
    ):
        with pytest.raises(ValueError, match="overlap or are out of"):
            find_gaps(MeterInterval(0, 9), bins)


def test_empty_support_is_a_full_gap_not_a_zero_energy_observation():
    window = MeterInterval(0, 10)
    coverage = assess_coverage(window, ())
    assert coverage.covered_us == 0
    assert coverage.gaps == (window,)
    assert coverage.missing_us == 10
    part = assess_coverage(window, (EnergyBin(MeterInterval(1, 7), IntegerBounds(40, 50)),))
    assert part.covered_us == 6 and part.missing_us == 4
    assert part.covered_energy_uj == IntegerBounds(40, 50)


def test_two_gaps_are_aggregated_before_rounding_outward():
    window = MeterInterval(0, 9)
    coverage = assess_coverage(window, (EnergyBin(MeterInterval(2, 6), IntegerBounds(9, 10)),))
    assert total_energy(coverage) is None
    assert total_energy(coverage, missing_power_uw=IntegerBounds(600_000, 1_300_000)) == (
        IntegerBounds(12, 17)
    )
    full = assess_coverage(window, (EnergyBin(window, IntegerBounds(9, 10)),))
    assert total_energy(full) == IntegerBounds(9, 10)


def test_gap_specific_bounds_do_not_transplant_evidence_to_another_interval():
    window = MeterInterval(0, 10)
    coverage = assess_coverage(window, (EnergyBin(MeterInterval(3, 7), IntegerBounds(9, 10)),))
    left, right = coverage.gaps
    side = IntegerBounds(2_000_000, 3_000_000)
    assert total_energy_by_gap(coverage, power_by_gap_uw={left: side}) is None
    assert total_energy_by_gap(
        coverage, power_by_gap_uw={left: side, right: IntegerBounds(4_000_000, 5_000_000)}
    ) == IntegerBounds(27, 34)
    with pytest.raises(ValueError, match="non-gap interval"):
        total_energy_by_gap(coverage, power_by_gap_uw={window: side})
