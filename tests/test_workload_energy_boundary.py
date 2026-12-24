"""Arithmetic controls for the separate workload-weight sensitivity."""

import json
from fractions import Fraction as F
from pathlib import Path

import pytest

from oma.matched_link import Medium, evaluate


def test_capacity_index_and_common_workload_can_rank_differently():
    weights = (F("0.1"), F("0.8"), F("0.1"))
    fractions = (F(0), F("0.3"), F(1))
    mean_u = sum(w * u for w, u in zip(weights, fractions, strict=True))
    power_a = 8 + 2 * mean_u
    power_b = 9 + mean_u
    assert power_a == F("8.68")
    assert power_b == F("9.34")
    assert F(800) / power_a < F(1000) / power_b
    common_rate = 800 * mean_u
    assert common_rate == 272
    common_b_power = 9 + common_rate / 1000
    assert common_b_power == F("9.272")
    assert power_a / common_rate < common_b_power / common_rate


@pytest.mark.parametrize(
    "profile, expected_mean, expected_delta, ranking",
    [
        (
            (("0.1", "0"), ("0.8", "0.1"), ("0.1", "1")),
            "0.18",
            ("0.013", "0.148"),
            "copper_lower_throughout_bounds",
        ),
        (
            (("0.1", "0"), ("0.8", "0.3"), ("0.1", "1")),
            "0.34",
            ("-0.091", "0.084"),
            "no_strict_advantage_throughout_bounds",
        ),
        (
            (("0.2", "0"), ("0.8", "1")),
            "0.8",
            ("-0.39", "-0.1"),
            "optical_lower_throughout_bounds",
        ),
    ],
)
def test_fixed_profile_weighted_arithmetic(profile, expected_mean, expected_delta, ranking):
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    config = json.loads(path.read_text())
    segments = [(F(w), F(u)) for w, u in profile]
    assert sum(w for w, _ in segments) == 1
    mean_u = sum(w * u for w, u in segments)
    assert mean_u == F(expected_mean)

    def mean_power(medium, boundary):
        # Evaluate each segment independently and retain idle energy.
        idle = F(str(config[medium]["idle_w"][boundary]))
        increment = F(str(config[medium]["incremental_full_load_w"][boundary]))
        return sum(w * (idle + u * increment) for w, u in segments)

    low = mean_power("optical", 0) - mean_power("copper", 1)
    high = mean_power("optical", 1) - mean_power("copper", 0)
    assert (low, high) == tuple(F(value) for value in expected_delta)
    copper = Medium.parse(config["copper"])
    optical = Medium.parse(config["optical"])
    result = evaluate(copper, optical, 0.15, float(mean_u), 0.9, 12000)
    assert result["comparison"] == ranking
    assert result["optical_minus_copper_power_w"] == pytest.approx(
        {"lo": float(low), "hi": float(high)}
    )
    for medium in ("copper", "optical"):
        assert result[medium]["useful_ceiling_aggregate_bps"] == pytest.approx(
            float(F(57600000000) * mean_u)
        )
    assert (
        evaluate(copper, optical, 0.35, float(mean_u), 0.9, 12000)["comparison"] == "not_comparable"
    )
