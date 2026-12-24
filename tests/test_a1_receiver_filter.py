"""Analytical controls for the ideal passive receiver-filter envelope."""

import math

import pytest

from oma.a1_receiver_filter import FixedSourceFilter, comparison


def test_candidate_filter_dc_and_recovery_are_separate_from_step_extrema():
    result = comparison()
    previous = result["lt1763"]
    alternate = result["adp7102"]
    monitor = result["supervisor_static_only"]
    assert alternate["max_dc_drop_v"] == pytest.approx(0.011052)
    assert alternate["static_min_v"] == pytest.approx(3.222948)
    assert previous["static_min_v"] < monitor["uv_recovery_max_v"]
    assert alternate["static_min_v"] > monitor["uv_recovery_max_v"]
    assert alternate["ideal_one_step_min_v"] < monitor["uv_recovery_max_v"]
    assert alternate["ideal_one_step_min_v"] > monitor["uv_assert_max_v"]
    assert alternate["ideal_one_step_max_v"] < monitor["ov_assert_min_v"]
    assert result["hardware_validated"] is False


@pytest.mark.parametrize("r", [0.1, 0.6324555320336759, 0.7368, 2.0])
@pytest.mark.parametrize("initial,final", [(0.0, 0.015), (0.015, 0.0), (0.004, 0.011)])
@pytest.mark.parametrize("inductance,capacitance", [(1e-6, 10e-6), (1.2e-6, 5e-6)])
def test_independent_rk4_energy_decreases_and_voltage_stays_in_envelope(
    r, initial, final, inductance, capacitance
):
    # Independently integrate original L di/dt = Vs - R*i - v;
    # C dv/dt = i - I_final, rather than using the transformed closed form.
    vs = 3.3
    model = FixedSourceFilter(vs, vs, r, r, inductance, inductance, capacitance, capacitance, 0.015)
    bound = model.bounds()
    i, v = initial, vs - r * initial
    dt = 10e-9
    v_final = vs - r * final
    energy = 0.5 * capacitance * (v - v_final) ** 2 + 0.5 * inductance * (i - final) ** 2

    def derivative(i, v):
        return (vs - r * i - v) / inductance, (i - final) / capacitance

    for _ in range(4000):
        a, b = derivative(i, v)
        d, e = derivative(i + dt * a / 2, v + dt * b / 2)
        f, g = derivative(i + dt * d / 2, v + dt * e / 2)
        h, j = derivative(i + dt * f, v + dt * g)
        i += dt * (a + 2 * d + 2 * f + h) / 6
        v += dt * (b + 2 * e + 2 * g + j) / 6
        next_energy = 0.5 * capacitance * (v - v_final) ** 2 + 0.5 * inductance * (i - final) ** 2
        assert next_energy <= energy + 1e-20
        assert bound["ideal_one_step_min_v"] - 1e-12 <= v
        assert v <= bound["ideal_one_step_max_v"] + 1e-12
        energy = next_energy


@pytest.mark.parametrize(
    "bad",
    [
        {"source_min_v": 4},
        {"resistance_max_ohm": 0},
        {"capacitance_min_f": math.nan},
        {"load_max_a": True},
    ],
)
def test_invalid_filter_parameters_rejected(bad):
    kwargs = dict(
        source_min_v=3.234,
        source_max_v=3.333,
        resistance_min_ohm=0.67,
        resistance_max_ohm=0.74,
        inductance_min_h=0.8e-6,
        inductance_max_h=1.2e-6,
        capacitance_min_f=5e-6,
        capacitance_max_f=12e-6,
        load_max_a=0.015,
    )
    with pytest.raises(ValueError):
        FixedSourceFilter(**(kwargs | bad))
