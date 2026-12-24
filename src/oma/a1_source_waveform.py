"""Bound source-voltage deviations in the ideal A1 passive filter.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from __future__ import annotations

import json
import math
from typing import cast

from oma.a1_receiver_filter import FixedSourceFilter, comparison
from oma.a1_receiver_repeated_load import repeated_load_bounds


def source_gain_l1(r_ohm: float, l_h: float, c_f: float) -> float:
    """L1 norm of the impulse response of H(s)=1/(LC*s²+RC*s+1)."""
    for value in (r_ohm, l_h, c_f):
        if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
            raise ValueError("Positive finite R, L and C required")
    zeta = r_ohm / (2 * math.sqrt(l_h / c_f))
    if zeta >= 1:
        return 1.0
    b = math.sqrt((1 - zeta) * (1 + zeta))
    exponent = -zeta * math.pi / b
    negative_area = math.exp(exponent) / -math.expm1(exponent)
    return 1 + 2 * negative_area


def bounded_source(
    model: FixedSourceFilter, deviation_v: float, recovery_min_v: float, recovery_max_v: float
) -> dict[str, float | bool | None]:
    """Enclose bounded source and load history with no extra homogeneous energy.

    The static source interval covers fixed reference voltages. The deviation is
    a separate, symmetric bound on actual source history about that reference,
    not peak-to-peak ripple. Recovery thresholds are static only.
    """
    if (
        isinstance(deviation_v, bool)
        or not math.isfinite(deviation_v)
        or deviation_v < 0
        or not all(math.isfinite(v) for v in (recovery_min_v, recovery_max_v))
        or recovery_min_v >= recovery_max_v
    ):
        raise ValueError("Finite nonnegative deviation and ordered recovery limits required")
    load_bounds = repeated_load_bounds(model)
    lower = float(load_bounds["ideal_repeated_load_min_v"])
    upper = float(load_bounds["ideal_repeated_load_max_v"])
    gain = source_gain_l1(model.resistance_min_ohm, model.inductance_max_h, model.capacitance_min_f)
    allowance = gain * deviation_v
    budget = min(lower - recovery_min_v, recovery_max_v - upper) / gain
    return {
        "source_deviation_bound_v": deviation_v,
        "maximum_source_gain_l1": gain,
        "source_allowance_v": allowance,
        "ideal_min_v": lower - allowance,
        "ideal_max_v": upper + allowance,
        "strict_recovery_deviation_ceiling_v": budget if budget > 0 else None,
        "strictly_inside_static_recovery_band": deviation_v < budget,
        "hardware_validated": False,
    }


def waveform_comparison() -> dict[str, object]:
    fixed = comparison()
    adp = FixedSourceFilter(**cast(dict[str, float], fixed["inputs_adp7102"]))
    lt = FixedSourceFilter(**cast(dict[str, float], fixed["inputs_lt1763"]))
    monitor = cast(dict[str, float], fixed["supervisor_static_only"])
    low, high = monitor["uv_recovery_max_v"], monitor["ov_recovery_min_v"]
    return {
        "scope": "ideal constant RLC, bounded actual source and load histories",
        "supervisor_static_only": monitor,
        "adp7102": [bounded_source(adp, d, low, high) for d in (0, 0.005, 0.006)],
        "lt1763": bounded_source(lt, 0, low, high),
        "excluded": [
            "unbounded startup or additional initial energy",
            "regulator stability or prediction of source waveform",
            "unmodeled parasitics and voltage-dependent or time-varying components",
            "physical measurement error, supervisor timing and receiver readiness",
        ],
        "hardware_validated": False,
    }


if __name__ == "__main__":
    print(json.dumps(waveform_comparison(), indent=2, allow_nan=False))
