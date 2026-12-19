from dataclasses import replace
from fractions import Fraction as F

from oma.meter_counter import CounterReading
from oma.meter_coverage import MeterInterval
from oma.meter_integration import (
    RangeEvidence,
    Substitution,
    bound_reported,
    correction_set,
    mean_difference_w,
    mean_power_w,
    qualify,
)
from oma.paired_link import IntegerBounds


def test_substitution_replaces_and_does_not_double_count_inserted_energy():
    e = Substitution("event", MeterInterval(0, 600_000), (F(4), F(12)), (F(8), F(8)), "fixture")
    assert e.correction_uj == (F(-2_400_000), F(2_400_000))
    small = Substitution("small", MeterInterval(0, 1), (F(1), F(2)), (F(3), F(4)), "fixture")
    assert small.correction_uj == (F(-3), F(-1))


def test_replacement_intervals_must_be_distinct_and_fully_inside_window():
    e = Substitution("event", MeterInterval(0, 5), (F(1), F(1)), (F(2), F(2)), "fixture")
    second = replace(e, event="other", window=MeterInterval(5, 10))
    assert correction_set(MeterInterval(0, 10), (second, e)) == ((F(-10), F(-10)), ())
    assert correction_set(MeterInterval(0, 9), (e, e, second)) == (
        None,
        (
            "duplicate_substitution_identity",
            "substitution_crosses_accepted_window",
            "overlapping_substitutions",
        ),
    )


def evidence(state="none"):
    return RangeEvidence(
        "E1",
        "epoch-a",
        "both-switches",
        "synthetic",
        MeterInterval(0, 600_000_000),
        state,
        True,
        True,
        True,
    )


def test_fixed_ranges_do_not_absolve_clipping_or_floor_risks():
    e = replace(
        evidence("unknown"), clipping_excluded=False, floor_excluded=None, full_range_record=None
    )
    assert e.exclusions() == (
        "range_record_incomplete_or_unknown",
        "clipping_not_excluded",
        "current_floor_not_excluded",
        "internal_substitution_not_bounded",
    )


def endpoints(total=4_800_000_000):
    return (
        CounterReading(0, "E1", "epoch-a", IntegerBounds(0, 0)),
        CounterReading(600_000_000, "E1", "epoch-a", IntegerBounds(total, total)),
    )


def test_monotonic_counter_does_not_validate_wrong_epoch_range_witness():
    e = evidence()
    assert bound_reported(e.window, *endpoints(), e, continuous=True)[0] == (
        F(4_800_000_000),
        F(4_800_000_000),
    )
    wrong = replace(e, epoch="different-epoch")
    assert bound_reported(e.window, *endpoints(), wrong, continuous=True) == (
        None,
        ("range_evidence_window_or_channel_mismatch",),
    )


def test_counter_replay_withholds_unknown_or_missing_substitution_intervals():
    for state, expected in [
        ("bounded", "missing_substitution_bounds"),
        ("unknown", "internal_substitution_not_bounded"),
    ]:
        e = evidence(state)
        result = qualify(e.window, *endpoints(), e, (), continuous=True)
        assert result.reasons == (expected,)
        assert result.corrected_uj is None


def test_negative_only_import_total_is_not_clipped_to_zero():
    e = evidence("bounded")
    mark = Substitution("1", MeterInterval(0, 10), (F(1), F(1)), (F(2), F(2)), "synthetic")
    result = qualify(e.window, *endpoints(5), e, (mark,), continuous=True)
    assert result.reasons == ("corrected_total_inconsistent_with_import_energy",)


def test_known_internal_substitution_creates_a_four_milliwatt_mean_bound():
    e = evidence("bounded")
    mark = Substitution("1", MeterInterval(0, 600_000), (F(4), F(12)), (F(8), F(8)), "invented")
    result = qualify(e.window, *endpoints(), e, (mark,), continuous=True)
    assert result.corrected_uj == (F(4_797_600_000), F(4_802_400_000))
    assert mean_power_w(result) == (F("7.996"), F("8.004"))


def test_corrected_difference_can_erase_apparent_advantage():
    e = evidence()
    a = qualify(e.window, *endpoints(4_798_200_000), e, (), continuous=True)
    f = evidence("bounded")
    mark = Substitution("1", MeterInterval(0, 600_000), (F(4), F(12)), (F(8), F(8)), "invented")
    b = qualify(f.window, *endpoints(), f, (mark,), continuous=True)
    assert mean_difference_w(a, b) == (F("-0.001"), F("0.007"))
    assert mean_difference_w(a, replace(b, scope="one-switch")) is None
