"""Synthetic transition histories, not bench measurements."""

import pytest

from oma.pilot_drift import TimedWindow
from oma.pilot_history import LinkEvent, count_exposures, settling_issues, trace_history


def test_event_join_preserves_switch_reset_and_unchanged_states():
    windows = (
        TimedWindow("r0", "copper", 10, 20),
        TimedWindow("r1", "fiber", 30, 40),
        TimedWindow("r2", "fiber", 50, 60),
        TimedWindow("r3", "fiber", 70, 80),
    )
    events = (LinkEvent("switch", 22, 25, "fiber"), LinkEvent("reset", 63, 68, "fiber"))
    report = trace_history(windows, events, initial="copper")
    assert [(r.exposure, r.event_id, r.settling_us) for r in report] == [
        ("initial", None, None),
        ("switched", "switch", 5),
        ("unchanged", "switch", 25),
        ("reset", "reset", 2),
    ]
    assert [r.event_predecessor for r in report] == [None, "copper", "copper", "fiber"]


def test_unknown_recovery_and_mismatched_medium_are_not_silently_assumed():
    windows = (TimedWindow("r0", "copper", 5, 10), TimedWindow("r1", "copper", 15, 20))
    report = trace_history(windows, (LinkEvent("acquired", 11, 12, "copper"),))
    assert [(r.exposure, r.settling_us) for r in report] == [
        ("unknown", None),
        ("unknown", 3),
    ]
    with pytest.raises(ValueError, match="disagrees with window"):
        trace_history(windows, (), initial="fiber")


def test_overlapping_physical_event_disrupts_window_but_touching_edges_do_not():
    windows = (
        TimedWindow("r0", "copper", 0, 10),
        TimedWindow("r1", "copper", 10, 20),
        TimedWindow("r2", "fiber", 25, 30),
    )
    result = trace_history(windows, (LinkEvent("switch", 10, 25, "fiber"),), initial="copper")
    assert [r.exposure for r in result] == ["initial", "disrupted", "switched"]
    assert result[1].settling_us is None
    assert result[2].settling_us == 0


def test_invalid_event_order_and_duplicate_identifiers_fail_closed():
    windows = (TimedWindow("r1", "copper", 0, 10),)
    with pytest.raises(ValueError, match="overlap or are out of order"):
        trace_history(windows, (LinkEvent("a", 20, 23, "copper"), LinkEvent("b", 22, 26, "fiber")))
    with pytest.raises(ValueError, match="duplicate event_id"):
        trace_history(windows, (LinkEvent("a", 20, 23, "copper"), LinkEvent("a", 23, 26, "fiber")))


def test_exposure_is_summarized_per_medium_without_pooling_unknowns():
    windows = (
        TimedWindow("r0", "copper", 10, 20),
        TimedWindow("r1", "fiber", 30, 40),
        TimedWindow("r2", "fiber", 50, 60),
    )
    events = (LinkEvent("switch", 22, 25, "fiber"), LinkEvent("gap", 49, 51, None))
    rows = trace_history(windows, events, initial="copper")
    assert count_exposures(rows, medium="copper").initial == 1
    fiber = count_exposures(rows, medium="fiber")
    assert (fiber.switched, fiber.disrupted, fiber.unchanged) == (1, 1, 0)


def test_settling_checks_preserve_unknowns_and_allow_exact_threshold():
    windows = (
        TimedWindow("a", "copper", 0, 10),
        TimedWindow("b", "fiber", 20, 21),
        TimedWindow("c", "fiber", 24, 25),
        TimedWindow("d", "fiber", 30, 40),
        TimedWindow("e", "copper", 50, 60),
    )
    events = (
        LinkEvent("switch", 12, 19, "fiber"),
        LinkEvent("gap", 34, 35, None),
        LinkEvent("reacquire", 41, 44, "copper"),
    )
    history = trace_history(windows, events, initial="copper")
    assert settling_issues(history, copper_min_us=2, fiber_min_us=5) == (
        ("a", "unknown_settling_time"),
        ("b", "below_settling_minimum"),
        ("d", "event_overlaps_window"),
        ("e", "unknown_link_history"),
    )
    with pytest.raises(ValueError, match="settling minima"):
        settling_issues(history, copper_min_us=True, fiber_min_us=5)


def test_prior_rejected_attempt_and_round_trip_are_visible_in_the_same_row():
    windows = (TimedWindow("a", "fiber", 0, 10), TimedWindow("b", "fiber", 40, 50))
    events = (
        LinkEvent("switch-at-rejected-copper-attempt", 12, 15, "copper"),
        LinkEvent("return-to-fiber", 20, 25, "fiber"),
    )
    report = trace_history(windows, events, initial="fiber")
    assert report[1].completed_event_ids == ("switch-at-rejected-copper-attempt", "return-to-fiber")
    assert report[1].exposure == "switched"
    assert report[1].event_predecessor == "copper"


def test_disrupted_row_preserves_all_events_overlapping_it():
    history = trace_history(
        (TimedWindow("a", "copper", 0, 20),),
        (LinkEvent("to-fiber", 2, 5, "fiber"), LinkEvent("back", 8, 12, "copper")),
        initial="copper",
    )
    assert history[0].overlapping_event_ids == ("to-fiber", "back")
