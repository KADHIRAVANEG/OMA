import pytest

from oma.pilot_counter import difference_modulo, difference_without_wrap


def test_nonwrapping_difference_remains_integer_at_large_offsets():
    assert difference_without_wrap(2**72, 2**72 + 1).events == 1


def test_nonwrapping_decline_is_not_a_negative_event_count():
    result = difference_without_wrap(10, 4)
    assert (result.status, result.events) == ("inconsistent", None)


def test_nonwrapping_limit_is_inclusive_and_independent():
    assert difference_without_wrap(4, 9, known_max=5).events == 5
    assert difference_without_wrap(4, 9, known_max=4).events is None
    assert difference_without_wrap(4, 4, known_max=0).events == 0


@pytest.mark.parametrize("value", [-1, True, 2.0])
def test_malformed_counter_value_rejected(value):
    with pytest.raises(ValueError, match="nonnegative integer"):
        difference_without_wrap(value, 10)


def test_one_wrap_can_be_resolved_with_an_independent_bound():
    assert difference_modulo(250, 3, width_bits=8, known_max=9).events == 9
    assert difference_modulo(250, 3, width_bits=8, known_max=8).status == "inconsistent"


def test_increase_or_no_change_do_not_disprove_full_wrap():
    assert difference_modulo(10, 15, width_bits=8, known_max=260).events == 5
    assert difference_modulo(10, 15, width_bits=8, known_max=261).status == "ambiguous"
    assert difference_modulo(15, 15, width_bits=8, known_max=256).status == "ambiguous"
    assert difference_modulo(15, 15, width_bits=8, known_max=None).events is None


def test_width_is_checked_before_wrap_arithmetic():
    with pytest.raises(ValueError, match="does not fit"):
        difference_modulo(256, 0, width_bits=8, known_max=10)


def test_counter_identity_and_epoch_must_both_match():
    from dataclasses import replace

    from oma.pilot_counter import CounterIdentity, continuity_issue

    identity = CounterIdentity("run-a", "rx", "namespace", "ns0", "proc-snmp", "RcvbufErrors")
    assert continuity_issue(identity, identity, before_epoch="a", after_epoch="a") is None
    assert continuity_issue(identity, identity, before_epoch=None, after_epoch="a") == (
        "counter_epoch_not_established"
    )
    assert continuity_issue(identity, identity, before_epoch="a", after_epoch="b") == (
        "counter_epoch_changed"
    )
    for name, value in [
        ("run_id", "run-b"),
        ("host_id", "another-rx"),
        ("scope_id", "ns1"),
        ("source", "snmp-agent"),
        ("counter", "InErrors"),
    ]:
        assert (
            continuity_issue(
                identity, replace(identity, **{name: value}), before_epoch="a", after_epoch="a"
            )
            == "counter_identity_changed"
        )


def test_placement_uses_all_possible_read_times_not_the_midpoints():
    from oma.pilot_counter import ReadTime, TrialTime, read_placement

    trial = TrialTime("local-a", 0, 20)
    assert read_placement(ReadTime("local-a", -3, 0), ReadTime("local-a", 20, 40), trial) == (
        "surrounds"
    )
    assert read_placement(ReadTime("local-a", -3, 1), ReadTime("local-a", 20, 40), trial) == (
        "uncertain_overlap"
    )
    assert read_placement(ReadTime("local-a", 1, 2), ReadTime("local-a", 18, 20), trial) == (
        "inside"
    )
    assert read_placement(ReadTime("local-a", 0, 0), ReadTime("local-a", 20, 20), trial) == (
        "equal"
    )
    assert read_placement(ReadTime("local-a", -3, -2), ReadTime("local-a", -1, 0), trial) == (
        "disjoint"
    )


def test_unaligned_clocks_and_overlapping_read_bounds_are_unusable():
    from oma.pilot_counter import CounterTimeError, ReadTime, TrialTime, read_placement

    trial = TrialTime("a", 0, 20)
    with pytest.raises(CounterTimeError, match="clock_not_aligned"):
        read_placement(ReadTime("a", 0, 0), ReadTime("b", 20, 20), trial)
    with pytest.raises(CounterTimeError, match="read_order_not_established"):
        read_placement(ReadTime("a", 0, 20), ReadTime("a", 20, 21), trial)


def test_only_a_surrounding_zero_delta_excludes_trial_events():
    from oma.pilot_counter import TrialCount, trial_event_bounds

    assert trial_event_bounds(0, "surrounds") == TrialCount(0, 0)
    assert trial_event_bounds(3, "surrounds") == TrialCount(0, 3)
    assert trial_event_bounds(0, "inside") == TrialCount(0, None)
    assert trial_event_bounds(3, "inside") == TrialCount(3, None)
    assert trial_event_bounds(3, "equal") == TrialCount(3, 3)
    assert trial_event_bounds(3, "uncertain_overlap") == TrialCount(0, None)
    assert trial_event_bounds(3, "disjoint") == TrialCount(0, None)


def test_integrated_assessment_distinguishes_zero_missing_and_outside():
    from dataclasses import replace

    from oma.pilot_counter import (
        CounterIdentity,
        CounterRepresentation,
        CounterSample,
        ReadTime,
        TrialCount,
        TrialTime,
        assess_counter,
    )

    identity = CounterIdentity("run-a", "rx", "namespace", "ns0", "proc-snmp", "RcvbufErrors")
    before = CounterSample(identity, "epoch", ReadTime("clock-a", -1, 0), 250)
    after = CounterSample(identity, "epoch", ReadTime("clock-a", 20, 21), 3)
    window = TrialTime("clock-a", 0, 20)
    model = CounterRepresentation(8, "synthetic register width", 10, "synthetic event limit")
    bounded = assess_counter(before, after, window, model, trial_run_id="run-a")
    assert (bounded.status, bounded.trial_events) == (
        "scoped_activity_unresolved",
        TrialCount(0, 9),
    )
    zero = assess_counter(before, replace(after, value=250), window, model, trial_run_id="run-a")
    assert zero.status == "no_scoped_events_in_trial"
    absent = assess_counter(before, replace(after, value=None), window, model, trial_run_id="run-a")
    assert absent.reason == "counter_read_unavailable"
    for run, epoch, expected in (
        ("run-b", "epoch", "counter_not_bound_to_trial_run"),
        ("run-a", "new-epoch", "counter_epoch_changed"),
    ):
        result = assess_counter(
            before, replace(after, epoch=epoch), window, model, trial_run_id=run
        )
        assert result.reason == expected and result.trial_events is None


def test_declaring_an_event_limit_requires_evidence():
    from oma.pilot_counter import CounterRepresentation

    with pytest.raises(ValueError, match="independent event-limit evidence"):
        CounterRepresentation(8, "synthetic width", 10)
