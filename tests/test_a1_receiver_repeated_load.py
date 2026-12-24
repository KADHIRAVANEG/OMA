"""Independent quadrature and original-state integration of the bounded-load model."""

import math

import pytest

from oma.a1_receiver_filter import FixedSourceFilter
from oma.a1_receiver_repeated_load import (
    negative_impulse_area_ohm,
    repeated_load_bounds,
    repeated_load_comparison,
)


def normalized_density(u, zeta, z0):
    # (Ohms per normalized time) independently invert the impedance.
    if zeta == 1.0:
        return z0 * math.exp(-u) * (1 + u)
    if zeta < 1:
        b = math.sqrt(1 - zeta**2)
        return z0 * math.exp(-zeta * u) * (math.cos(b * u) + zeta / b * math.sin(b * u))
    b = math.sqrt(zeta**2 - 1)
    return (
        0.5
        * z0
        * ((1 + zeta / b) * math.exp((-zeta + b) * u) + (1 - zeta / b) * math.exp((-zeta - b) * u))
    )


@pytest.mark.parametrize("zeta", [0.25, 0.6870818728506815, 0.9, 1.0, 1.2, 2.0])
def test_independent_quadrature_positive_minus_negative_is_dc_resistance(zeta):
    l_h, c_f = 1.2e-6, 5e-6
    z0 = math.sqrt(l_h / c_f)
    resistance = 2 * zeta * z0
    # Truncate well beyond the slow exponential tail, midpoints for both lobes.
    decay = zeta if zeta <= 1 else zeta - math.sqrt(zeta**2 - 1)
    horizon = 40 / decay
    n = math.ceil(horizon / 0.002)
    dt = horizon / n
    positive = negative = 0.0
    for k in range(n):
        value = normalized_density((k + 0.5) * dt, zeta, z0) * dt
        positive += max(value, 0)
        negative += max(-value, 0)
    assert positive - negative == pytest.approx(resistance, abs=3e-7)
    assert negative == pytest.approx(negative_impulse_area_ohm(resistance, l_h, c_f), abs=3e-7)


def test_critical_damping_boundary_and_box_monotonicity():
    z0 = math.sqrt(1.2e-6 / 5e-6)
    areas = [
        negative_impulse_area_ohm(2 * zeta * z0, 1.2e-6, 5e-6)
        for zeta in (0.25, 0.5, 0.9, 0.99, 0.999, 1.001, 2.0)
    ]
    assert areas == sorted(areas, reverse=True)
    assert areas[-3] < 1e-20
    assert areas[-2:] == [0.0, 0.0]
    worst = negative_impulse_area_ohm(0.6732, 1.2e-6, 5e-6)
    for r in (0.6732, 0.70, 0.7368):
        for l_h in (0.8e-6, 1.0e-6, 1.2e-6):
            for c_f in (5e-6, 8e-6, 12e-6):
                assert negative_impulse_area_ohm(r, l_h, c_f) <= worst


def test_whole_box_and_dc_limits():
    result = repeated_load_comparison()
    alternate = result["adp7102"]
    assert alternate["negative_impulse_area_max_ohm"] == pytest.approx(0.057118397, abs=1e-9)
    assert alternate["repeated_load_allowance_v"] == pytest.approx(0.000856776, abs=1e-9)
    assert alternate["ideal_repeated_load_min_v"] == pytest.approx(3.222091224, abs=1e-9)
    assert alternate["ideal_repeated_load_max_v"] == pytest.approx(3.333856776, abs=1e-9)
    monitor = result["supervisor_static_only"]
    assert alternate["ideal_repeated_load_min_v"] > monitor["uv_recovery_max_v"]
    assert alternate["ideal_repeated_load_max_v"] < monitor["ov_recovery_min_v"]
    assert result["hardware_validated"] is False
    critical = FixedSourceFilter(3.3, 3.3, 1.0, 1.0, 1e-6, 1e-6, 10e-6, 10e-6, 0.015)
    bound = repeated_load_bounds(critical)
    assert bound["ideal_repeated_load_min_v"] == pytest.approx(3.3 - 1.0 * 0.015)
    assert bound["ideal_repeated_load_max_v"] == 3.3


@pytest.mark.parametrize("minimize_voltage", [True, False])
def test_sign_selected_pulses_approach_fixed_corner_bound(minimize_voltage):
    # Choose historical load based on sign of the impulse at the target time.
    # Integrate the original two-state equations with exact switching boundaries.
    vs, r, l_h, c_f, imax = 3.234, 0.6732, 1.2e-6, 5e-6, 0.015
    tau = math.sqrt(l_h * c_f)
    z0 = math.sqrt(l_h / c_f)
    zeta = r / (2 * z0)
    b = math.sqrt(1 - zeta**2)
    theta = math.pi - math.acos(zeta)
    horizon_u = 45 / zeta
    roots = [0.0, horizon_u]
    k = 0
    while (root := (theta + k * math.pi) / b) < horizon_u:
        roots.append(root)
        k += 1
    roots.sort(reverse=True)
    current, voltage = 0.0, vs  # settled, dark load before history

    def deriv(i, v, load):
        return (vs - r * i - v) / l_h, (i - load) / c_f

    for start, stop in zip(roots, roots[1:], strict=False):
        positive = normalized_density((start + stop) / 2, zeta, z0) > 0
        load = imax if positive == minimize_voltage else 0.0
        duration = (start - stop) * tau
        steps = max(1, math.ceil(duration / 10e-9))
        dt = duration / steps
        for _ in range(steps):
            a, b1 = deriv(current, voltage, load)
            d, e = deriv(current + dt * a / 2, voltage + dt * b1 / 2, load)
            f, g = deriv(current + dt * d / 2, voltage + dt * e / 2, load)
            h, j = deriv(current + dt * f, voltage + dt * g, load)
            current += dt * (a + 2 * d + 2 * f + h) / 6
            voltage += dt * (b1 + 2 * e + 2 * g + j) / 6
    model = FixedSourceFilter(vs, vs, r, r, l_h, l_h, c_f, c_f, imax)
    result = repeated_load_bounds(model)
    edge = result["ideal_repeated_load_min_v" if minimize_voltage else "ideal_repeated_load_max_v"]
    assert voltage == pytest.approx(edge, abs=1e-8)


@pytest.mark.parametrize(
    "params", [(0, 1e-6, 5e-6), (0.7, -1e-6, 5e-6), (0.7, 1e-6, math.nan), (True, 1e-6, 5e-6)]
)
def test_invalid_inputs_rejected(params):
    with pytest.raises(ValueError):
        negative_impulse_area_ohm(*params)
