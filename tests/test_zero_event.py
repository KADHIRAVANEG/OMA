from dataclasses import replace
from fractions import Fraction as F

import pytest

from oma.zero_event import (
    Observation,
    Plan,
    assess,
    excludes_target,
    minimum_units,
    upper_bound_ppm,
)


@pytest.mark.parametrize(("target", "expected"), [(F(".05"), 59), (F(".01"), 299)])
def test_minimum_units_separates_neighboring_designs(target, expected):
    assert minimum_units(target, F(".05")) == expected
    assert not excludes_target(expected - 1, target, F(".05"))
    assert excludes_target(expected, target, F(".05"))


def test_inclusive_tail_at_the_exact_cut_boundary():
    assert excludes_target(2, F(1, 2), F(1, 4))
    assert not excludes_target(2, F(1, 2), F(249, 1000))


def test_rounded_bound_is_smallest_conservative_grid_point():
    for n in (1, 2, 3, 10, 59, 299):
        p = upper_bound_ppm(n, F(".05"))
        assert excludes_target(n, F(p, 1_000_000), F(".05"))
        assert not excludes_target(n, F(p - 1, 1_000_000), F(".05"))
    assert upper_bound_ppm(3, F(".05")) == 631_597


def test_unattainable_target_is_not_reported_as_maximum_success():
    assert minimum_units(F(1, 100_000), F(".05")) is None


P = Plan(
    "fiber",
    "fixed-service",
    "at-least-one interruption",
    600,
    ("a", "b", "c"),
    "hypothetical independent units",
    F(".05"),
    F(".05"),
)
OBS = tuple(Observation(u, P.medium, P.profile, P.event, 600, True, False) for u in P.units)


def test_clean_blocks_do_not_inherit_the_packet_denominator():
    out = assess(P, OBS)
    assert out.state == "zero_observed_but_underpowered"
    assert out.planned_units == 3
    assert out.upper_ppm == 631_597


def test_complete_roster_cannot_be_replaced_by_complete_rows_only():
    out = assess(P, OBS[:-1])
    assert out.missing_units == ("c",)
    assert out.upper_ppm is None


@pytest.mark.parametrize("change", [{"horizon_complete": False}, {"event_seen": None}])
def test_inadequate_horizon_or_unknown_event_is_not_no_event(change):
    out = assess(P, (*OBS[:2], replace(OBS[2], **change)))
    assert out.incomplete_units == ("c",)
    assert out.upper_ppm is None


def test_explicit_observed_event_disables_zero_event_method():
    out = assess(P, (*OBS[:2], replace(OBS[2], event_seen=True, horizon_complete=False)))
    assert out.observed_event_units == ("c",)
    assert out.state == "observed_event_zero_only_method"
    assert out.upper_ppm is None


def test_no_independence_declaration_no_inference():
    assert assess(replace(P, independent_equal_exposure_basis=None), OBS).upper_ppm is None


@pytest.mark.parametrize(
    "change",
    [
        {"profile": "another"},
        {"medium": "copper"},
        {"exposure_seconds": 599},
        {"unit": "other"},
        {"unit": "a"},
        {"event": "a different failure"},
    ],
)
def test_duplicate_unplanned_or_noncomparable_units_fail_closed(change):
    with pytest.raises(ValueError):
        assess(P, (*OBS[:2], replace(OBS[2], **change)))


def test_frozen_synthetic_case_replays_with_both_digests():
    from hashlib import sha256
    from pathlib import Path

    from oma.zero_event_io import replay

    fixtures = Path("docs/research/fixtures")
    plan = (fixtures / "zero-event-plan.json").read_bytes()
    observations = (fixtures / "zero-event-observations.json").read_bytes()
    result = replay(plan, observations)
    assert result["plan_sha256"] == sha256(plan).hexdigest()
    assert result["observations_sha256"] == sha256(observations).hexdigest()
    assert result["minimum_units"] == 59
    assert isinstance(result["assessment"], dict)
    assert result["assessment"]["upper_ppm"] == 631_597
