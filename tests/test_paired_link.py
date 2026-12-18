"""Synthetic qualification fixtures, not measured link performance."""

from fractions import Fraction

import pytest

from oma.paired_link import IntegerBounds, Observation, compare, directional_rates, qualification


def make(forward, reverse, duration=1_000_000, qualified=True):
    return Observation(duration, IntegerBounds(*forward), IntegerBounds(*reverse), qualified)


def test_equal_rates_allow_different_window_durations():
    copper = make((1000, 1000), (800, 800))
    optical = make((2000, 2000), (1600, 1600), duration=2_000_000)
    assert qualification(copper, optical, minimum_bps=800, tolerance_ppm=0) == ()


def test_equal_aggregate_rates_do_not_hide_directional_mismatch():
    copper = make((1100, 1100), (900, 900))
    optical = make((900, 900), (1100, 1100))
    assert qualification(copper, optical, minimum_bps=800, tolerance_ppm=0) == (
        "forward_rates_not_matched",
        "reverse_rates_not_matched",
    )


def test_tolerance_includes_equality_but_uses_conservative_rate_edges():
    copper = make((990, 1000), (1000, 1000))
    optical = make((1000, 1000), (1000, 1000))
    assert qualification(copper, optical, minimum_bps=990, tolerance_ppm=10_000) == ()
    assert qualification(copper, optical, minimum_bps=990, tolerance_ppm=9_999) == (
        "forward_rates_not_matched",
    )


def test_service_and_minimum_rate_gate_survive_a_perfect_match():
    copper = make((100, 100), (100, 100), qualified=False)
    optical = make((100, 100), (100, 100))
    assert qualification(copper, optical, minimum_bps=101, tolerance_ppm=0) == (
        "copper_service_unqualified",
        "forward_below_minimum_rate",
        "reverse_below_minimum_rate",
    )


@pytest.mark.parametrize("lo,hi", [(-1, 0), (2, 1), (0, True), (0.5, 1)])
def test_reject_invalid_integer_bounds(lo, hi):
    with pytest.raises(ValueError, match="ordered nonnegative integers"):
        IntegerBounds(lo, hi)


@pytest.mark.parametrize(
    "optical_energy,expected",
    [((13, 14), "optical_lower"), ((14, 15), "unresolved"), ((21, 22), "copper_lower")],
)
def test_compare_disjoint_or_touching_energy_bounds(optical_energy, expected):
    copper = make((500_000, 500_000), (500_000, 500_000))
    optical = make((625_000, 625_000), (625_000, 625_000), duration=1_250_000)
    result = compare(
        copper,
        optical,
        copper_energy_uj=IntegerBounds(12, 16),
        optical_energy_uj=IntegerBounds(*optical_energy),
        minimum_bps=500_000,
        tolerance_ppm=0,
    )
    assert result.outcome == expected
    assert result.copper_pj_per_bit == (12, 16)
    assert result.optical_pj_per_bit == tuple(Fraction(x * 4, 5) for x in optical_energy)


def test_payload_uncertainty_can_prevent_a_power_only_ranking():
    copper = make((450_000, 550_000), (450_000, 550_000))
    optical = make((450_000, 550_000), (450_000, 550_000))
    result = compare(
        copper,
        optical,
        copper_energy_uj=IntegerBounds(12, 12),
        optical_energy_uj=IntegerBounds(11, 11),
        minimum_bps=450_000,
        tolerance_ppm=200_000,
    )
    assert result.outcome == "unresolved"
    assert result.optical_pj_per_bit == (10, Fraction(110, 9))
    assert result.copper_pj_per_bit == (Fraction(120, 11), Fraction(40, 3))


def test_no_ratio_is_emitted_for_unqualified_zero_payload():
    copper = make((0, 0), (0, 0), qualified=False)
    optical = make((0, 0), (0, 0))
    result = compare(
        copper,
        optical,
        copper_energy_uj=IntegerBounds(0, 10),
        optical_energy_uj=IntegerBounds(9, 12),
        minimum_bps=1,
        tolerance_ppm=0,
    )
    assert result.outcome == "not_comparable"
    assert "nonpositive_energy_lower_bound" in result.reasons
    assert result.copper_pj_per_bit is result.optical_pj_per_bit is None


@pytest.mark.parametrize("lo,hi", [(0, 601), (599, 599), (601, 602)])
def test_elapsed_range_requires_positive_bounds_containing_nominal(lo, hi):
    bits = IntegerBounds(1, 1)
    with pytest.raises(ValueError, match="positive and contain elapsed_us"):
        Observation(600, bits, bits, True, IntegerBounds(lo, hi))


def test_elapsed_uncertainty_withholds_energy_at_nearly_matched_rates():
    duration = 600_000_000
    copper_bits = IntegerBounds(900_000_000 * 600, 900_000_000 * 600)
    optical_bits = IntegerBounds(909_000_000 * 600, 909_000_000 * 600)
    time = IntegerBounds(duration - 250_000, duration + 250_000)
    rate_gate = {"minimum_bps": 800_000_000, "tolerance_ppm": 10_000}
    copper_exact = Observation(duration, copper_bits, copper_bits, True)
    optical_exact = Observation(duration, optical_bits, optical_bits, True)
    assert qualification(copper_exact, optical_exact, **rate_gate) == ()
    copper = Observation(duration, copper_bits, copper_bits, True, time)
    optical = Observation(duration, optical_bits, optical_bits, True, time)
    result = compare(
        copper,
        optical,
        copper_energy_uj=IntegerBounds(4_800_000_000, 4_800_000_000),
        optical_energy_uj=IntegerBounds(4_700_000_000, 4_700_000_000),
        **rate_gate,
    )
    assert result.outcome == "not_comparable"
    assert result.reasons == ("forward_rates_not_matched", "reverse_rates_not_matched")
    assert result.copper_pj_per_bit is result.optical_pj_per_bit is None


def test_duration_upper_bound_can_fail_the_absolute_floor():
    bits = IntegerBounds(1_000, 1_000)
    observed = Observation(1_000_000, bits, bits, True, IntegerBounds(999_900, 1_000_100))
    assert qualification(observed, observed, minimum_bps=1_000, tolerance_ppm=1_000) == (
        "forward_below_minimum_rate",
        "reverse_below_minimum_rate",
    )


def test_exact_duration_interval_preserves_boundaries():
    bits = IntegerBounds(1_000, 1_000)
    exact = Observation(1_000_000, bits, bits, True)
    point = Observation(1_000_000, bits, bits, True, IntegerBounds(1_000_000, 1_000_000))
    assert qualification(exact, point, minimum_bps=1_000, tolerance_ppm=0) == ()


def test_rate_diagnostic_is_exact_and_preserves_direction_and_medium():
    copper = make((900, 920), (500, 500))
    optical = make((1_800, 1_810), (0, 0), duration=2_000_000)
    forward, reverse = directional_rates(copper, optical)
    assert forward.direction == "forward"
    assert forward.copper_bps == (900, 920)
    assert forward.optical_bps == (900, 905)
    assert forward.match_floor == Fraction(45, 46)
    assert reverse.direction == "reverse"
    assert reverse.match_floor is None
    assert directional_rates(optical, copper)[0].match_floor == forward.match_floor
