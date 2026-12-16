"""Distance qualifies service and changes delay, not fixed-load power."""

import json
from pathlib import Path

import pytest

from oma.matched_link import run


def test_route_length_changes_loss_and_propagation_not_provisioned_watts():
    fixture = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    config = json.loads(fixture.read_text(encoding="utf-8"))
    near, far, unqualified, failed = run(
        {**config, "distance_m": [0.05, 0.25, 0.35, 0.45], "utilization": [0.8]}
    )["cases"]
    for name, slope, index in (
        ("copper", (52, 43), (1.7, 2.2)),
        ("optical", (1.5, 0.25), (1.45, 1.65)),
    ):
        first, second = near[name], far[name]
        assert first["budget_status"] == second["budget_status"] == "within_budget"
        for field in (
            "provisioned_power_w",
            "useful_ceiling_aggregate_bps",
            "energy_per_useful_bit_pj",
        ):
            assert first[field] == second[field]
        for bound, loss_slope, n_eff in zip(("lo", "hi"), slope, index, strict=True):
            first_margin = first["loss_margin_db"][bound]
            second_margin = second["loss_margin_db"][bound]
            assert second_margin - first_margin == pytest.approx(-0.2 * loss_slope)
            first_latency = first["one_way_frame_latency_ns"][bound]
            second_latency = second["one_way_frame_latency_ns"][bound]
            assert second_latency - first_latency == pytest.approx(0.2 * n_eff * 1e9 / 299_792_458)
    assert near["comparison"] == far["comparison"] == "optical_lower_throughout_bounds"
    assert near["optical_minus_copper_power_w"] == far["optical_minus_copper_power_w"]
    for row, copper_status in ((unqualified, "uncertain"), (failed, "over_budget")):
        assert row["copper"]["budget_status"] == copper_status
        assert row["optical"]["budget_status"] == "within_budget"
        assert row["copper"]["provisioned_power_w"] == near["copper"]["provisioned_power_w"]
        assert row["copper"]["one_way_frame_latency_ns"] is None
        assert row["optical_minus_copper_power_w"] is None
        assert row["comparison"] == "not_comparable"
