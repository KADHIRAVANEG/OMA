"""Synthetic acquisition provenance, not physical measurements."""

from dataclasses import replace

import pytest

from oma.capture_identity import (
    BoundCapture,
    CapturedInput,
    CaptureIdentity,
    CaptureWindow,
    TrialPlan,
    verify_trial,
)
from oma.meter_coverage import MeterInterval


def identity():
    return CaptureIdentity("test-session", "run-1", "copper", "meter", "pair-ac", "host", "boot-1")


@pytest.mark.parametrize(
    "field,value", [("session", ""), ("epoch", " epoch"), ("medium", "x"), ("role", "x")]
)
def test_identity_needs_experiment_medium_role_and_timebase(field, value):
    with pytest.raises(ValueError, match="capture"):
        replace(identity(), **{field: value})


def test_capture_window_requires_a_known_origin_mapping():
    local = MeterInterval(0, 600_000_000)
    mapped = CaptureWindow(identity(), local, 32).mapped
    assert mapped == MeterInterval(32, 600_000_032)
    with pytest.raises(ValueError, match="offset"):
        CaptureWindow(identity(), local, True)


def test_raw_bytes_and_sidecar_must_both_match_the_expected_capture():
    expected = CaptureWindow(identity(), MeterInterval(0, 600), 0)
    capture = BoundCapture.from_bytes(expected, b"copper capture")
    capture.check(expected, b"copper capture")
    with pytest.raises(ValueError, match="raw bytes"):
        capture.check(expected, b"fiber capture")
    wrong = replace(expected, identity=replace(expected.identity, run="wrong"))
    with pytest.raises(ValueError, match="planned role"):
        BoundCapture.from_bytes(wrong, b"same bytes").check(expected, b"same bytes")


def trial():
    common = MeterInterval(10, 610)
    local = MeterInterval(0, 600)
    return TrialPlan(
        common,
        tuple(
            CaptureWindow(replace(identity(), role=role), local, 10)
            for role in ("meter", "forward_receiver", "reverse_receiver")
        ),
    )


def test_plan_rejects_role_duplicates_mixed_trials_and_wrong_clock_mapping():
    plan = trial()
    a, b, c = plan.captures
    for captures, error in (
        ((a, b, b), "one of each"),
        ((a, b, replace(c, identity=replace(c.identity, session="other"))), "one session"),
        ((a, b, replace(c, offset_to_trial_us=11)), "does not map"),
    ):
        with pytest.raises(ValueError, match=error):
            TrialPlan(plan.common, captures)


def test_complete_join_is_order_independent_and_allows_equal_bytes_across_roles():
    plan = trial()
    captures = tuple(
        CapturedInput(BoundCapture.from_bytes(window, b"identical payload"), b"identical payload")
        for window in reversed(plan.captures)
    )
    assert len(verify_trial(plan, captures)) == 3
    with pytest.raises(ValueError, match="missing capture"):
        verify_trial(plan, captures[:-1])
    with pytest.raises(ValueError, match="duplicate capture"):
        verify_trial(plan, (*captures, captures[0]))
