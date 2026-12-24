"""Source waveform enclosure: independent quadrature and two-state integration."""

import math

import pytest

from oma.a1_receiver_filter import FixedSourceFilter
from oma.a1_source_waveform import bounded_source, source_gain_l1, waveform_comparison


def density(u, zeta):
    if zeta < 1:
        b = math.sqrt(1 - zeta**2)
        return math.exp(-zeta * u) * math.sin(b * u) / b
    if zeta == 1:
        return u * math.exp(-u)
    b = math.sqrt(zeta**2 - 1)
    return (math.exp((-zeta + b) * u) - math.exp((-zeta - b) * u)) / (2 * b)


@pytest.mark.parametrize("zeta", [0.25, 0.68708187285, 0.9, 1.0, 1.2, 2.0])
def test_independent_quadrature(zeta):
    l_h, c_f = 1.2e-6, 5e-6
    r = 2 * zeta * math.sqrt(l_h / c_f)
    decay = zeta if zeta <= 1 else zeta - math.sqrt(zeta**2 - 1)
    horizon = 40 / decay
    steps = math.ceil(horizon / 0.001)
    dt = horizon / steps
    signed = absolute = 0.0
    for j in range(steps):
        sample = density((j + 0.5) * dt, zeta) * dt
        signed += sample
        absolute += abs(sample)
    assert signed == pytest.approx(1, abs=1e-7)
    assert absolute == pytest.approx(source_gain_l1(r, l_h, c_f), abs=3e-7)


def test_corner_and_recovery_budget():
    result = waveform_comparison()
    zero, five, six = result["adp7102"]
    assert zero["maximum_source_gain_l1"] == pytest.approx(1.10806301054)
    assert zero["strict_recovery_deviation_ceiling_v"] == pytest.approx(0.005770264, abs=1e-8)
    assert five["ideal_min_v"] > result["supervisor_static_only"]["uv_recovery_max_v"]
    assert five["strictly_inside_static_recovery_band"]
    assert six["ideal_min_v"] < result["supervisor_static_only"]["uv_recovery_max_v"]
    assert not six["strictly_inside_static_recovery_band"]
    assert result["lt1763"]["strict_recovery_deviation_ceiling_v"] is None
    assert not result["hardware_validated"]
    for r in (0.6732, 0.70, 0.7368):
        for l_h in (0.8e-6, 1.0e-6, 1.2e-6):
            for c_f in (5e-6, 8e-6, 12e-6):
                assert source_gain_l1(r, l_h, c_f) <= zero["maximum_source_gain_l1"] + 1e-14


@pytest.mark.parametrize("minimum", [True, False])
def test_joint_adversarial_histories_original_state(minimum):
    vs, r, l_h, c_f, imax, d = 3.234, 0.6732, 1.2e-6, 5e-6, 0.015, 0.005
    tau = math.sqrt(l_h * c_f)
    zeta = r / (2 * math.sqrt(l_h / c_f))
    b = math.sqrt(1 - zeta**2)
    theta = math.pi - math.acos(zeta)
    horizon = 45 / zeta
    # Source and load kernels have different roots. Choose independent
    # sign-selected histories using their union as exact switching boundaries.
    roots = [0.0, horizon]
    for offset in (math.pi, theta):
        k = 0
        while (root := (offset + k * math.pi) / b) < horizon:
            roots.append(root)
            k += 1
    roots.sort(reverse=True)
    i, v = 0.0, vs
    for start, stop in zip(roots, roots[1:], strict=False):
        u = (start + stop) / 2
        h_positive = math.sin(b * u) > 0
        z_positive = math.cos(b * u) + zeta / b * math.sin(b * u) > 0
        source = vs + (d if h_positive != minimum else -d)
        load = imax if z_positive == minimum else 0.0

        def deriv(current, voltage, source=source, load=load):
            return (source - r * current - voltage) / l_h, (current - load) / c_f

        duration = (start - stop) * tau
        steps = max(1, math.ceil(duration / 10e-9))
        dt = duration / steps
        for _ in range(steps):
            a, aa = deriv(i, v)
            c, cc = deriv(i + dt * a / 2, v + dt * aa / 2)
            e, ee = deriv(i + dt * c / 2, v + dt * cc / 2)
            g, gg = deriv(i + dt * e, v + dt * ee)
            i += dt * (a + 2 * c + 2 * e + g) / 6
            v += dt * (aa + 2 * cc + 2 * ee + gg) / 6
    model = FixedSourceFilter(vs, vs, r, r, l_h, l_h, c_f, c_f, imax)
    bound = bounded_source(model, d, 3.1, 3.5)
    assert v == pytest.approx(bound["ideal_min_v" if minimum else "ideal_max_v"], abs=1e-8)


@pytest.mark.parametrize("value", [-1, math.nan, math.inf, True])
def test_invalid_deviation(value):
    model = FixedSourceFilter(3.3, 3.3, 1.0, 1.0, 1e-6, 1e-6, 10e-6, 10e-6, 0.015)
    with pytest.raises(ValueError):
        bounded_source(model, value, 3.1, 3.5)
