"""Favorable optical power cannot bypass optical loss-budget qualification."""

import pytest

from oma.matched_link import Bounds, Medium, evaluate


def point_power_medium(watts, fixed_loss):
    return Medium(
        idle_w=Bounds(watts, watts),
        incremental_full_load_w=Bounds(0, 0),
        fixed_loss_db=Bounds(*fixed_loss),
        loss_per_m_db=Bounds(4, 4),
        allowed_loss_db=Bounds(5, 5),
        effective_index=Bounds(1.5, 1.5),
        endpoint_latency_ns=Bounds(3, 3),
    )


@pytest.mark.parametrize(
    ("fixed_loss", "margin", "status"),
    [
        ((4, 4), (0, 0), "within_budget"),
        ((4, 5), (-1, 0), "uncertain"),
        ((5, 6), (-2, -1), "over_budget"),
    ],
)
def test_optical_must_close_worst_case_budget_before_power_ranking(fixed_loss, margin, status):
    copper = point_power_medium(0.5, (1, 2))
    optical = point_power_medium(0.25, fixed_loss)

    result = evaluate(copper, optical, 0.25, 0.5, 1, 12_000)

    assert result["copper"]["budget_status"] == "within_budget"
    assert result["copper"]["useful_ceiling_aggregate_bps"] == 32e9
    stats = result["optical"]
    assert stats["budget_status"] == status
    assert stats["loss_margin_db"] == {"lo": margin[0], "hi": margin[1]}
    assert stats["provisioned_power_w"] == {"lo": 0.25, "hi": 0.25}
    if status == "within_budget":
        assert stats["useful_ceiling_aggregate_bps"] == 32e9
        assert result["comparison"] == "optical_lower_throughout_bounds"
        assert result["optical_minus_copper_power_w"] == {"lo": -0.25, "hi": -0.25}
    else:
        assert stats["useful_ceiling_aggregate_bps"] is None
        assert stats["one_way_frame_latency_ns"] is None
        assert stats["energy_per_useful_bit_pj"] is None
        assert result["comparison"] == "not_comparable"
        assert result["optical_minus_copper_power_w"] is None
        assert result["strict_advantage_utilization_domains"] is None
