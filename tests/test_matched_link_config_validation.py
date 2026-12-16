"""Malformed assumptions must not be accepted as comparable research cases."""

import json
from pathlib import Path

import pytest

from oma.matched_link import run


@pytest.fixture
def config():
    fixture = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    return json.loads(fixture.read_text(encoding="utf-8"))


def test_unrecognized_units_field_is_rejected(config):
    config["distance_mm"] = [50]
    with pytest.raises(ValueError, match="config must contain exactly"):
        run(config)


def test_missing_loss_allowance_cannot_implicitly_default(config):
    del config["optical"]["allowed_loss_db"]
    with pytest.raises(ValueError, match="medium must contain exactly"):
        run(config)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("idle_w", [0.3, 0.2], "lower endpoint must not exceed upper endpoint"),
        ("incremental_full_load_w", [-0.1, 0.1], "must be nonnegative"),
        ("fixed_loss_db", 4.2, r"must be \[low, high\]"),
        ("loss_per_m_db", [True, 42], "must be numeric"),
        ("allowed_loss_db", [14, float("inf")], "must be finite"),
        ("effective_index", [0.9, 1.5], "must be at least 1"),
        ("endpoint_latency_ns", [-1, 2], "must be nonnegative"),
    ],
)
def test_invalid_medium_bounds_are_rejected(config, field, value, message):
    config["optical"][field] = value
    with pytest.raises(ValueError, match=message):
        run(config)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("distance_m", [], "distance_m must be a nonempty list"),
        ("distance_m", [-0.01], "distance_m must be nonnegative"),
        ("utilization", 0.5, "utilization must be a nonempty list"),
        ("utilization", [0.5, 1.01], "utilization must be in"),
        ("payload_fraction", 0, "payload_fraction must be in"),
        ("frame_bits", True, "frame_bits must be a positive integer"),
    ],
)
def test_invalid_workload_is_rejected(config, field, value, message):
    config[field] = value
    with pytest.raises(ValueError, match=message):
        run(config)
