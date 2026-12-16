"""Independent workload transformations separate numerator, denominator and delay."""

import json
from pathlib import Path

import pytest

from oma.matched_link import run


@pytest.fixture
def config():
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    return {
        **json.loads(path.read_text(encoding="utf-8")),
        "distance_m": [0.1],
        "utilization": [0.75],
        "payload_fraction": 1,
        "frame_bits": 4000,
    }


def test_smaller_payload_fraction_increases_energy_without_changing_the_comparison(config):
    baseline = run(config)["cases"][0]
    changed = run({**config, "payload_fraction": 0.5})["cases"][0]
    for name in ("copper", "optical"):
        first, second = baseline[name], changed[name]
        assert first["useful_ceiling_aggregate_bps"] == pytest.approx(48e9)
        assert second["useful_ceiling_aggregate_bps"] == pytest.approx(24e9)
        for bound in ("lo", "hi"):
            assert second["energy_per_useful_bit_pj"][bound] == pytest.approx(
                first["energy_per_useful_bit_pj"][bound] * 2
            )
        for field in (
            "provisioned_power_w",
            "one_way_frame_latency_ns",
            "budget_status",
            "loss_margin_db",
        ):
            assert second[field] == first[field]
    assert changed["comparison"] == baseline["comparison"]
    assert changed["optical_minus_copper_power_w"] == baseline["optical_minus_copper_power_w"]


def test_frame_size_changes_one_direction_serialization_not_energy(config):
    baseline = run(config)["cases"][0]
    changed = run({**config, "frame_bits": 12000})["cases"][0]
    for name in ("copper", "optical"):
        first, second = baseline[name], changed[name]
        for bound in ("lo", "hi"):
            assert second["one_way_frame_latency_ns"][bound] - first["one_way_frame_latency_ns"][
                bound
            ] == pytest.approx(250)
        for field in (
            "provisioned_power_w",
            "useful_ceiling_aggregate_bps",
            "energy_per_useful_bit_pj",
            "loss_margin_db",
        ):
            assert second[field] == first[field]
    assert changed["comparison"] == baseline["comparison"]


def test_useful_energy_falls_with_load_despite_increasing_watts(config):
    # At fixed payload fraction, doubling load doubles the denominator but
    # does not double total power because idle watts are paid at both loads.
    quarter, half = run({**config, "utilization": [0.25, 0.5]})["cases"]
    for name in ("copper", "optical"):
        first, second = quarter[name], half[name]
        assert second["useful_ceiling_aggregate_bps"] == 2 * first["useful_ceiling_aggregate_bps"]
        for bound in ("lo", "hi"):
            assert second["provisioned_power_w"][bound] > first["provisioned_power_w"][bound]
            assert (
                second["energy_per_useful_bit_pj"][bound] < first["energy_per_useful_bit_pj"][bound]
            )
            # The difference between the reported energies is exactly the
            # idle term divided by the high-load rate, expressed in pJ.
            index = 0 if bound == "lo" else 1
            assert (
                first["energy_per_useful_bit_pj"][bound] - second["energy_per_useful_bit_pj"][bound]
            ) == pytest.approx(config[name]["idle_w"][index] * 1e12 / 32e9)
