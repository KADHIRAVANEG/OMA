"""A crossover is not inevitable, even when both modeled media qualify."""

import pytest

from oma.matched_link import Bounds, Medium, evaluate

FULL_POSITIVE_LOAD_DOMAIN = {
    "lower": 0,
    "upper": 1,
    "include_lower": False,
    "include_upper": True,
}


def point_medium(idle_w, increment_w):
    return Medium(
        idle_w=Bounds(idle_w, idle_w),
        incremental_full_load_w=Bounds(increment_w, increment_w),
        fixed_loss_db=Bounds(2, 2),
        loss_per_m_db=Bounds(1, 1),
        allowed_loss_db=Bounds(5, 5),
        effective_index=Bounds(1.5, 1.5),
        endpoint_latency_ns=Bounds(3, 3),
    )


@pytest.mark.parametrize(
    ("optical_idle", "optical_increment", "comparison", "winner"),
    [
        (0.3, 0.5, "copper_lower_throughout_bounds", "copper_lower"),
        (0.1, 0.5, "optical_lower_throughout_bounds", "optical_lower"),
        (0.2, 0.5, "equal_throughout_bounds", None),
        (0.4, 0.4, "copper_lower_throughout_bounds", "copper_lower"),
    ],
)
def test_no_crossover_in_positive_load_domain(optical_idle, optical_increment, comparison, winner):
    copper = point_medium(0.2, 0.5)
    optical = point_medium(optical_idle, optical_increment)
    domains = dict.fromkeys(("optical_lower", "copper_lower"))
    if winner is not None:
        domains[winner] = FULL_POSITIVE_LOAD_DOMAIN

    # The last fixture has unequal slopes but intersects at u=2, outside the model domain.
    for load in (0.01, 0.5, 1.0):
        result = evaluate(copper, optical, 0.15, load, 0.9, 12_000)
        assert result["comparison"] == comparison
        assert result["strict_advantage_utilization_domains"] == domains
        if winner is None:
            assert result["optical_minus_copper_power_w"] == {"lo": 0, "hi": 0}
            assert (
                result["copper"]["energy_per_useful_bit_pj"]
                == result["optical"]["energy_per_useful_bit_pj"]
            )
