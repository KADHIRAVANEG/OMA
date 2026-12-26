"""Matched raw bandwidth must not become unequal after per-channel rounding."""

from dataclasses import replace
from pathlib import Path

import pytest

from oma.analysis import break_even
from oma.config import load
from oma.models import evaluate

ROOT = Path(__file__).resolve().parents[1]


def pair():
    electrical = next(iter(load(ROOT / "scenarios/short-electrical.yaml").links.values()))
    optical = next(iter(load(ROOT / "scenarios/short-optical.yaml").links.values()))
    electrical = replace(
        electrical,
        rate_bps=25e9,
        channels=1,
        ber=0,
        availability=1,
        utilization=1,
        protocol_efficiency=1,
        si_efficiency=1,
        active_power_w=2,
        idle_power_w=0,
        equalization_power_w=0,
        loss_budget_db=100,
    )
    optical = replace(
        optical,
        channels=11,
        active_power_w=1,
        idle_power_w=0,
        laser_power_w=0,
        si_efficiency=1,
        loss_budget_db=100,
    )
    return electrical, optical


def test_rounded_quotient_cannot_disqualify_equal_declared_aggregate():
    e, o = pair()
    raw = e.rate_bps * e.channels
    assert (raw / o.channels) * o.channels < raw
    result = break_even(e, o)
    assert result["normalized_raw_bandwidth_bps"] == raw
    assert result["first_qualifying_distance_m"] == 0
    normal = replace(o, rate_bps=raw / o.channels)
    assert evaluate(normal).raw_bandwidth_bps < raw
    assert evaluate(normal, normalized_raw_bps=raw).raw_bandwidth_bps == raw


@pytest.mark.parametrize("change", [{"si_efficiency": 0.999999999999}, {"failed": True}])
def test_genuine_service_deficit_is_not_treated_as_rounding(change):
    e, o = pair()
    assert break_even(e, replace(o, **change))["first_qualifying_distance_m"] is None


def test_equal_power_is_not_strict_advantage():
    e, o = pair()
    assert break_even(e, replace(o, active_power_w=2))["first_qualifying_distance_m"] is None


@pytest.mark.parametrize("raw", [0, -1, True, float("inf"), float("nan")])
def test_invalid_normalized_raw_rate_rejected(raw):
    _, o = pair()
    with pytest.raises(ValueError, match="raw rate"):
        evaluate(o, normalized_raw_bps=raw)
