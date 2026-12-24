from fractions import Fraction

from oma.paired_link import IntegerBounds as Bounds
from oma.pilot_reconnect import PowerChange, reconnect_power_change


def test_reconnect_uses_each_duration_and_bounds_signed_and_absolute_changes():
    assert reconnect_power_change(
        Bounds(790, 810), Bounds(100, 100), Bounds(1600, 1630), Bounds(200, 200)
    ) == PowerChange(Fraction(-100), Fraction(250), Fraction(0), Fraction(250))


def test_reconnect_negative_direction_reflects_to_absolute_floor():
    assert reconnect_power_change(
        Bounds(800, 810), Bounds(100, 100), Bounds(760, 770), Bounds(100, 100)
    ) == PowerChange(Fraction(-500), Fraction(-300), Fraction(300), Fraction(500))


def test_duration_bounds_are_not_replaced_with_the_midpoint():
    change = reconnect_power_change(Bounds(9, 9), Bounds(2, 3), Bounds(12, 12), Bounds(3, 4))
    assert change == PowerChange(Fraction(-1500), Fraction(1000), Fraction(0), Fraction(1500))


def test_cumulative_display_alone_can_outsize_a_useful_effect():
    from oma.pilot_reconnect import ShakedownBudget, display_preflight_mw

    budget = ShakedownBudget(minimum_effect_mw=100, acceptable_reconnect_mw=40)
    assert (
        display_preflight_mw(
            resolution_wh=Fraction(1, 100),
            before_duration_us=600_000_000,
            after_duration_us=600_000_000,
        )
        == 120
        > budget.minimum_effect_mw
    )
    assert (
        display_preflight_mw(
            resolution_wh=Fraction(1, 100),
            before_duration_us=1_200_000_000,
            after_duration_us=600_000_000,
        )
        == 90
        > budget.acceptable_reconnect_mw
    )


def test_reconnect_budget_leaves_headroom_for_other_comparison_uncertainty():
    import pytest

    from oma.pilot_reconnect import ShakedownBudget

    for ceiling in (0, 100, 101, True):
        with pytest.raises(ValueError, match="below the useful effect"):
            ShakedownBudget(100, ceiling)


def _window(run_id, start, *, profile="load", medium="copper", energy=None):
    from oma.pilot_drift import TimedWindow
    from oma.pilot_reconnect import BenchWindow

    return BenchWindow(
        TimedWindow(run_id, medium, start, start + 100),
        profile,
        "setup",
        "meter-boundary",
        "clock",
        energy or Bounds(800, 800),
        Bounds(100, 100),
        "linked_idle" if profile == "linked-idle" else "qualified_load",
    )


def test_same_medium_control_requires_coverage_boundary_clock_and_service():
    from dataclasses import replace

    from oma.pilot_reconnect import comparability_issues

    before, after = _window("a", 0), _window("b", 140)
    assert comparability_issues(before, after) == ()
    assert comparability_issues(before, replace(after, energy_uj=None)) == (
        "meter_coverage_unknown",
    )
    assert comparability_issues(before, replace(after, boundary_id="different")) == (
        "setup_or_boundary_changed",
    )
    assert comparability_issues(before, replace(after, clock_id="other-clock")) == (
        "clock_changed",
    )
    assert comparability_issues(before, _window("b", 40, medium="fiber")) == (
        "medium_or_profile_changed",
        "windows_not_ordered",
    )
    assert comparability_issues(before, replace(after, service="linked_idle")) == (
        "after_service_unqualified",
    )


def _attempt(attempt_id="p1", start=0, *, profile="load", after_energy=None, medium="copper"):
    from oma.pilot_history import LinkEvent, ObservedSpan
    from oma.pilot_reconnect import ReconnectAttempt

    return ReconnectAttempt(
        attempt_id,
        _window(f"{attempt_id}-before", start, profile=profile, medium=medium),
        _window(
            f"{attempt_id}-after", start + 140, profile=profile, medium=medium, energy=after_energy
        ),
        (LinkEvent(f"{attempt_id}-event", start + 105, start + 120, medium),),
        ObservedSpan(start, start + 240),
        f"{attempt_id}-event",
    )


def test_witness_rejects_missing_capture_multiple_changes_and_short_settle():
    from dataclasses import replace

    from oma.pilot_history import LinkEvent
    from oma.pilot_reconnect import reconnect_witness

    known = _attempt()
    assert reconnect_witness(known, settling_min_us=20) == ("p1-event", None)
    assert (
        reconnect_witness(known, settling_min_us=21)[1] == "post_reconnect_settling_below_minimum"
    )
    assert reconnect_witness(replace(known, capture_span=None), settling_min_us=0)[1] == (
        "transition_history_incomplete"
    )
    double = replace(known, events=(*known.events, LinkEvent("again", 125, 130, "copper")))
    assert reconnect_witness(double, settling_min_us=0)[1] == (
        "single_same_medium_reconnect_not_established"
    )
    overlapping = replace(known, events=(LinkEvent("during", 90, 120, "copper"),))
    assert reconnect_witness(overlapping, settling_min_us=0)[1] == "transition_overlaps_observation"


def test_gate_keeps_unresolved_apart_from_exceeding_and_does_not_infer_intervention():
    from dataclasses import replace

    from oma.pilot_reconnect import ShakedownBudget, assess_attempt

    budget = ShakedownBudget(1000, 300)
    assert (
        assess_attempt(_attempt(after_energy=Bounds(780, 830)), budget, settling_min_us=0).status
        == "within_budget"
    )
    assert (
        assess_attempt(_attempt(after_energy=Bounds(830, 850)), budget, settling_min_us=0).status
        == "unresolved"
    )
    assert (
        assess_attempt(_attempt(after_energy=Bounds(831, 850)), budget, settling_min_us=0).status
        == "exceeds_budget"
    )
    other_reset = replace(_attempt(), physical_reconnect_id=None)
    result = assess_attempt(other_reset, budget, settling_min_us=0)
    assert result.issues == ("physical_reconnect_not_independently_identified",)
    assert result.change is None


def _plan():
    from oma.pilot_reconnect import ShakedownBudget, ShakedownPlan, Stratum

    return ShakedownPlan(
        (Stratum("copper", "linked-idle"), Stratum("copper", "load")),
        2,
        20,
        ShakedownBudget(1000, 300),
        "setup",
        "meter-boundary",
        "clock",
    )


def _all_controls():
    return (
        _attempt("i1", 0, profile="linked-idle"),
        _attempt("i2", 250, profile="linked-idle"),
        _attempt("l1", 500),
        _attempt("l2", 750),
    )


def test_plan_keeps_all_strata_and_does_not_turn_missing_controls_into_pass():
    from oma.pilot_reconnect import shakedown

    plan, attempts = _plan(), _all_controls()
    assert shakedown(plan, attempts).status == "screen_pass"
    insufficient = shakedown(plan, attempts[:2])
    assert insufficient.status == "insufficient_evidence"
    assert insufficient.strata[1].total_attempts == 0
    assert insufficient.strata[1].largest_absolute_hi_mw is None


def test_one_known_budget_failure_is_not_averaged_away_by_clean_controls():
    from oma.pilot_reconnect import shakedown

    plan, attempts = _plan(), _all_controls()
    failed = shakedown(plan, (*attempts, _attempt("bad", 1000, after_energy=Bounds(850, 850))))
    assert failed.status == "rework_bench"
    assert failed.strata[1].largest_absolute_lo_mw == 500
    assert failed.strata[1].total_attempts == 3


def test_distinct_labels_do_not_turn_one_reconnect_or_window_into_replication():
    from dataclasses import replace

    import pytest

    from oma.pilot_history import LinkEvent
    from oma.pilot_reconnect import check_control_reuse

    a = _attempt()
    b = _attempt("p2")
    renamed_event = LinkEvent("new-name", 105, 120, "copper")
    with pytest.raises(ValueError, match="physical reconnect reused"):
        check_control_reuse(
            (a, replace(b, events=(renamed_event,), physical_reconnect_id="new-name"))
        )
    with pytest.raises(ValueError, match="observation time reused"):
        check_control_reuse((a, replace(b, events=(), physical_reconnect_id=None)))
    with pytest.raises(ValueError, match="window identifier reused"):
        check_control_reuse((a, replace(b, before=a.before)))


def test_same_reconnect_may_witness_distinct_profiles_without_overlapping_reads():
    from dataclasses import replace

    from oma.pilot_history import LinkEvent, ObservedSpan
    from oma.pilot_reconnect import check_control_reuse

    event = LinkEvent("physical-event", 205, 215, "copper")
    span = ObservedSpan(0, 440)
    a = replace(
        _attempt("a", profile="linked-idle"),
        after=_window("a-after", 240, profile="linked-idle"),
        events=(event,),
        physical_reconnect_id=event.event_id,
        capture_span=span,
    )
    b = replace(
        _attempt("b", 100),
        after=_window("b-after", 340),
        events=(event,),
        physical_reconnect_id=event.event_id,
        capture_span=span,
    )
    check_control_reuse((a, b))


def _interleaved_reconnects(event_a, event_b, *, profile_b="load"):
    from dataclasses import replace

    from oma.pilot_history import ObservedSpan

    a = replace(
        _attempt("a"),
        after=_window("a-after", 240),
        events=(event_a,),
        physical_reconnect_id=event_a.event_id,
        capture_span=ObservedSpan(0, 340),
    )
    b = replace(
        _attempt("b", 100, profile=profile_b),
        after=_window("b-after", 340, profile=profile_b),
        events=(event_b,),
        physical_reconnect_id=event_b.event_id,
        capture_span=ObservedSpan(100, 440),
    )
    return a, b


def test_shifted_event_alias_previously_passed_whole_shakedown():
    import pytest

    from oma.pilot_history import LinkEvent
    from oma.pilot_reconnect import shakedown

    a, b = _interleaved_reconnects(
        LinkEvent("a-reset", 205, 215, "copper"), LinkEvent("b-reset", 206, 216, "copper")
    )
    # All four observation windows are distinct. Each isolated log claims one reset,
    # but both complete spans assert incompatible overlapping transition witnesses.
    idle = (
        _attempt("i1", 500, profile="linked-idle"),
        _attempt("i2", 750, profile="linked-idle"),
    )
    with pytest.raises(ValueError, match="distinct physical transition witnesses overlap"):
        shakedown(_plan(), (a, b, *idle))


def test_disjoint_reconnects_cannot_disappear_from_overlapping_complete_logs():
    import pytest

    from oma.pilot_history import LinkEvent
    from oma.pilot_reconnect import check_control_reuse

    a, b = _interleaved_reconnects(
        LinkEvent("a-reset", 200, 205, "copper"), LinkEvent("b-reset", 206, 215, "copper")
    )
    with pytest.raises(ValueError, match="shared transition omitted"):
        check_control_reuse((a, b))


def test_shared_history_can_retain_both_events_but_single_reset_gate_withholds():
    from dataclasses import replace

    from oma.pilot_history import LinkEvent
    from oma.pilot_reconnect import ShakedownBudget, assess_attempt, check_control_reuse

    events = (LinkEvent("a-reset", 200, 205, "copper"), LinkEvent("b-reset", 206, 215, "copper"))
    a, b = _interleaved_reconnects(*events)
    a, b = replace(a, events=events), replace(b, events=events)
    check_control_reuse((a, b))
    for attempt in (a, b):
        result = assess_attempt(attempt, ShakedownBudget(1000, 300), settling_min_us=20)
        assert result.status == "unusable"
        assert result.issues == ("single_same_medium_reconnect_not_established",)
