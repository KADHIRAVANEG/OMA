"""Synthetic practical-effect and uncertainty controls."""

from fractions import Fraction

import pytest

from oma.energy_margin import (
    EnergyBounds,
    QualifiedBlock,
    absolute_saving,
    as_run_power_ratio,
    block_influence,
    candidate_ratio,
    mean_block_savings,
    practical_check,
    practical_for_pair,
    relative_saving,
)
from oma.paired_link import PairedDecision


def test_ratio_uses_opposing_corners_and_keeps_exact_fraction():
    assert candidate_ratio(EnergyBounds(90, 110), EnergyBounds(84, 96)) == (
        Fraction(42, 55),
        Fraction(16, 15),
    )
    for a, b in ((0, 1), (True, 2), (1, 0.8), (2, 1)):
        with pytest.raises(ValueError, match="energy bounds"):
            EnergyBounds(a, b)


def test_strict_energy_win_need_not_establish_a_practical_relative_saving():
    ref = EnergyBounds(100, 101)
    candidate = EnergyBounds(90, 97)
    assert relative_saving(ref, candidate, minimum_ppm=50_000) == "unresolved"
    assert relative_saving(ref, candidate, minimum_ppm=30_000) == "established"
    assert relative_saving(ref, candidate, minimum_ppm=200_000) == "excluded"
    with pytest.raises(ValueError, match="relative saving"):
        relative_saving(ref, candidate, minimum_ppm=0)


def test_absolute_target_is_distinct_and_tolerates_exact_boundary():
    reference, candidate = EnergyBounds(100, 102), EnergyBounds(93, 97)
    assert absolute_saving(reference, candidate, minimum_pj_per_bit=3) == "established"
    assert absolute_saving(reference, candidate, minimum_pj_per_bit=4) == "unresolved"
    assert absolute_saving(reference, candidate, minimum_pj_per_bit=10) == "excluded"
    assert relative_saving(reference, candidate, minimum_ppm=50_000) == "unresolved"


def test_two_required_thresholds_use_the_same_uncertainty_corners():
    ref, candidate = EnergyBounds(100, 102), EnergyBounds(93, 97)
    check = practical_check(ref, candidate, minimum_ppm=50_000, minimum_pj_per_bit=3)
    assert (check.relative, check.absolute, check.together) == (
        "unresolved",
        "established",
        "unresolved",
    )
    assert practical_check(ref, candidate, minimum_ppm=50_000, minimum_pj_per_bit=10).together == (
        "excluded"
    )
    assert practical_check(ref, candidate, minimum_ppm=30_000, minimum_pj_per_bit=3).together == (
        "established"
    )


def test_upstream_withholding_stays_withheld_and_candidate_orientation_is_explicit():
    absent = PairedDecision("not_comparable", ("reverse_rates_not_matched",))
    settings = {"minimum_ppm": 50_000, "minimum_pj_per_bit": 3}
    assert practical_for_pair(absent, candidate="optical", **settings) is None
    observed = PairedDecision(
        "optical_lower", (), (Fraction(100), Fraction(101)), (Fraction(80), Fraction(90))
    )
    assert practical_for_pair(observed, candidate="optical", **settings).together == "established"
    assert practical_for_pair(observed, candidate="copper", **settings).together == "excluded"


def test_ratio_of_joules_per_bit_does_not_by_itself_identify_a_watt_difference():
    ref, candidate = EnergyBounds(101, 101), EnergyBounds(100, 100)
    loose = as_run_power_ratio(ref, candidate, verified_rate_tolerance_ppm=10_000)
    assert loose[0] < 1 < loose[1]
    assert as_run_power_ratio(ref, candidate, verified_rate_tolerance_ppm=0) == (
        Fraction(100, 101),
        Fraction(100, 101),
    )
    assert as_run_power_ratio(
        EnergyBounds(100, 100), EnergyBounds(98, 98), verified_rate_tolerance_ppm=10_000
    )[1] == Fraction(98, 99)


def test_block_summary_is_equal_weighted_with_no_spurious_precision():
    blocks = (
        QualifiedBlock("settled", EnergyBounds(100, 102), EnergyBounds(90, 95)),
        QualifiedBlock("repeat", EnergyBounds(100, 101), EnergyBounds(104, 104)),
    )
    assert mean_block_savings(blocks) == (Fraction(1, 2), Fraction(9, 2))
    with pytest.raises(ValueError, match="distinct"):
        mean_block_savings((blocks[0], blocks[0]))
    with pytest.raises(ValueError, match="at least one"):
        mean_block_savings(())


def test_leave_one_block_out_preserves_all_trials_even_when_sign_flips():
    blocks = (
        QualifiedBlock("a", EnergyBounds(100, 100), EnergyBounds(90, 90)),
        QualifiedBlock("b", EnergyBounds(100, 100), EnergyBounds(102, 103)),
        QualifiedBlock("c", EnergyBounds(100, 100), EnergyBounds(102, 102)),
    )
    assert mean_block_savings(blocks) == (Fraction(5, 3), Fraction(2))
    assert block_influence(blocks) == (
        ("a", Fraction(-5, 2), Fraction(-2)),
        ("b", Fraction(4), Fraction(4)),
        ("c", Fraction(7, 2), Fraction(4)),
    )
    with pytest.raises(ValueError, match="at least two"):
        block_influence(blocks[:1])
