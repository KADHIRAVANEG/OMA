"""Check independent power corners and the treatment of uncertain advantages."""

from itertools import product

import pytest

from oma.matched_link import Bounds, Medium, evaluate


def medium(idle, increment):
    return Medium(
        idle_w=Bounds(*idle),
        incremental_full_load_w=Bounds(*increment),
        fixed_loss_db=Bounds(0, 0),
        loss_per_m_db=Bounds(0, 0),
        allowed_loss_db=Bounds(1, 1),
        effective_index=Bounds(1, 1),
        endpoint_latency_ns=Bounds(0, 0),
    )


@pytest.mark.parametrize("load", [0.1, 0.5, 0.625, 1])
def test_delta_interval_encloses_and_attains_all_independent_power_corners(load):
    copper_idle, copper_increment = (0.2, 0.3), (0.8, 1.05)
    optical_idle, optical_increment = (0.35, 0.45), (0.4, 0.55)
    corners = [
        (optical_i + load * optical_inc) - (copper_i + load * copper_inc)
        for copper_i, copper_inc, optical_i, optical_inc in product(
            copper_idle, copper_increment, optical_idle, optical_increment
        )
    ]
    result = evaluate(
        medium(copper_idle, copper_increment),
        medium(optical_idle, optical_increment),
        0.2,
        load,
        0.8,
        1000,
    )
    delta = result["optical_minus_copper_power_w"]
    assert delta == pytest.approx({"lo": min(corners), "hi": max(corners)})
    # Marginal energy intervals compare with the same positive payload rate.
    copper, optical = result["copper"], result["optical"]
    rate = copper["useful_ceiling_aggregate_bps"]
    assert rate == optical["useful_ceiling_aggregate_bps"]
    cu_energy, op_energy = copper["energy_per_useful_bit_pj"], optical["energy_per_useful_bit_pj"]
    assert op_energy["lo"] - cu_energy["hi"] == pytest.approx(min(corners) * 1e12 / rate)
    assert op_energy["hi"] - cu_energy["lo"] == pytest.approx(max(corners) * 1e12 / rate)


def test_wider_power_uncertainty_can_remove_but_not_fabricate_an_optical_advantage():
    copper = medium((0.2, 0.2), (1, 1))
    narrow = medium((0.3, 0.4), (0.2, 0.3))
    wide = medium((0.2, 0.7), (0.1, 0.7))
    a = evaluate(copper, narrow, 0.2, 1, 1, 1000)
    b = evaluate(copper, wide, 0.2, 1, 1, 1000)
    assert a["comparison"] == "optical_lower_throughout_bounds"
    assert b["comparison"] == "no_strict_advantage_throughout_bounds"
    assert b["optical_minus_copper_power_w"] == pytest.approx({"lo": -0.9, "hi": 0.2})
    assert a["strict_advantage_utilization_domains"]["optical_lower"] is not None
    assert b["strict_advantage_utilization_domains"]["optical_lower"] is None
