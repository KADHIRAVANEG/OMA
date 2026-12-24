"""Ideal repeated-load enclosure for Target A A1, not a physical power-supply model.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from __future__ import annotations

import json
import math
from typing import cast

from oma.a1_receiver_filter import FixedSourceFilter, comparison


def negative_impulse_area_ohm(r_ohm: float, l_h: float, c_f: float) -> float:
    """Magnitude of the negative area of Z(s)=(L*s+R)/(LC*s²+RC*s+1)."""
    for value in (r_ohm, l_h, c_f):
        if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
            raise ValueError("Positive finite R, L and C required")
    z0 = math.sqrt(l_h / c_f)
    zeta = r_ohm / (2 * z0)
    if zeta >= 1:
        return 0.0
    b = math.sqrt((1 - zeta) * (1 + zeta))
    theta = math.pi - math.acos(zeta)
    ratio = zeta / b
    # Stable as the half-lobe factor approaches one; as zeta tends to one
    # the exponentially small negative area tends continuously to zero.
    return z0 * math.exp(-ratio * theta) / -math.expm1(-ratio * math.pi)


def repeated_load_bounds(model: FixedSourceFilter) -> dict[str, float | bool]:
    """Bound any input 0..Imax with fixed source/component values and settled history.

    This does not enclose arbitrary initial capacitor/inductor energy or source
    transients. Combine separate extremal R and negative area conservatively.
    """
    negative_area = negative_impulse_area_ohm(
        model.resistance_min_ohm, model.inductance_max_h, model.capacitance_min_f
    )
    allowance = model.load_max_a * negative_area
    static_drop = model.load_max_a * model.resistance_max_ohm
    return {
        "negative_impulse_area_max_ohm": negative_area,
        "repeated_load_allowance_v": allowance,
        "ideal_repeated_load_min_v": model.source_min_v - static_drop - allowance,
        "ideal_repeated_load_max_v": model.source_max_v + allowance,
        "hardware_validated": False,
    }


def repeated_load_comparison() -> dict[str, object]:
    previous = comparison()
    lt = FixedSourceFilter(**cast(dict[str, float], previous["inputs_lt1763"]))
    adp = FixedSourceFilter(**cast(dict[str, float], previous["inputs_adp7102"]))
    return {
        "scope": "ideal LTI RLC, fixed source, bounded load history or settled initial load",
        "lt1763": repeated_load_bounds(lt),
        "adp7102": repeated_load_bounds(adp),
        "supervisor_static_only": previous["supervisor_static_only"],
        "excluded": [
            "additional initial stored energy and startup",
            "regulator source droop and loop interaction",
            "nonlinear/time-varying components and coupled LED load",
            "physical supervisor timing and receiver readiness",
        ],
        "hardware_validated": False,
    }


if __name__ == "__main__":
    print(json.dumps(repeated_load_comparison(), indent=2, allow_nan=False))
