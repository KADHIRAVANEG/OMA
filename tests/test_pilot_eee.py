from dataclasses import replace

import pytest

from oma.pilot_eee import (
    PortState,
    Run,
    Segment,
    compare,
    operational_pair,
    screen,
    validate_roster,
)


def test_configured_and_operating_are_independent_observations():
    state = PortState("left/Gi1", "on", "off", True, "status/export-1")
    assert state.state == ("on", "off", True)
    with pytest.raises(ValueError, match="link_up"):
        PortState("left/Gi1", "on", "off", 1, "status/export-1")


@pytest.mark.parametrize(
    ("one", "two", "up", "expected"),
    [
        ("off", "off", True, "off"),
        ("off", "unknown", True, "unknown"),
        ("on", "off", True, "conflicting"),
        ("off", "off", False, "unknown"),
        ("off", "off", None, "unknown"),
        ("on", "on", True, "on"),
        ("off", "not_applicable", True, "conflicting"),
    ],
)
def test_two_live_endpoint_reports(one, two, up, expected):
    a = PortState("A", "on", one, True, "export")
    b = PortState("B", "on", two, up, "export")
    assert operational_pair(a, b) == expected


def test_metered_topology_cannot_reuse_one_port_in_two_segments():
    a, b = Segment("edge", "A:1", "B:1"), Segment("middle", "B:1", "C:1")
    validate_roster((a,))
    with pytest.raises(ValueError, match="unique"):
        validate_roster((a, b))


def run(capture="r1", operational="off"):
    rows = tuple(PortState(p, "on", operational, True, "synthetic") for p in ("A:1", "B:1"))
    return Run(
        capture, "both-ac", (Segment("trunk", "A:1", "B:1"),), 10, 20, 9, 21, True, rows, rows
    )


def test_run_binds_both_snapshots_to_the_required_roster_and_meter_window():
    good = run()
    assert not good.exclusions(1)
    assert replace(good, after=good.after[:1], witness_complete=None).exclusions(1) == (
        "missing_stable_link_and_setting_witness",
        "after:port_roster_mismatch",
    )
    assert good.exclusions(0) == ("snapshots_do_not_tightly_bracket_window",)


def test_readings_that_change_within_bracket_are_not_a_fixed_profile():
    before = run()
    changed = replace(before.after[0], administrative="off")
    result = screen(replace(before, after=(changed, before.after[1])), 1)
    assert result.reasons == ("trunk:state_changed_between_snapshots",)
    assert not result.states


def test_not_applicable_requires_an_explicit_documented_scope():
    r = run(operational="not_applicable")
    rows = tuple(replace(x, administrative="not_applicable") for x in r.before)
    r = replace(r, before=rows, after=rows)
    assert screen(r, 1).reasons == ("trunk:applicability_not_established",)
    declared = replace(r.segments[0], applicability_source="synthetic-specific-device-record")
    assert screen(replace(r, segments=(declared,)), 1).states == (("trunk", "not_applicable"),)


def test_same_admin_does_not_prove_matched_operating_profile():
    a, b = run(), run("r2", "on")
    mismatch = compare(a, b, max_bracket_us=1)
    assert mismatch.status == "implementation_bundle_only"
    assert mismatch.mismatched_roles == ("trunk",)
    assert compare(a, run("r2"), max_bracket_us=1).status == "same_observed_operational_profile"
    assert compare(a, a, max_bracket_us=1).reasons == ("capture_reused",)
    assert compare(a, run("r2", "unknown"), max_bracket_us=1).status == "insufficient_evidence"
