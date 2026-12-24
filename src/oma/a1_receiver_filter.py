"""Conditional A1 receiver-filter energy bound, not a regulator or SPICE model.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class FixedSourceFilter:
    """Box of candidate component/load limits for an ideal fixed source and one load step."""

    source_min_v: float
    source_max_v: float
    resistance_min_ohm: float
    resistance_max_ohm: float
    inductance_min_h: float
    inductance_max_h: float
    capacitance_min_f: float
    capacitance_max_f: float
    load_max_a: float

    def __post_init__(self) -> None:
        if any(
            isinstance(v, bool) or not math.isfinite(v) or v <= 0 for v in asdict(self).values()
        ):
            raise ValueError("All filter parameters must be positive finite quantities")
        for lo, hi in (
            (self.source_min_v, self.source_max_v),
            (self.resistance_min_ohm, self.resistance_max_ohm),
            (self.inductance_min_h, self.inductance_max_h),
            (self.capacitance_min_f, self.capacitance_max_f),
        ):
            if lo > hi:
                raise ValueError("Reversed filter interval")

    def bounds(self) -> dict[str, float | bool]:
        """Dissipative energy envelope for 0 <= initial/final load <= load_max_a.

        x = v - (Vs - R*I_final), y = i - I_final;
        E = (C*x*x + L*y*y)/2, E' = -R*y*y. Starting at equilibrium,
        x0 = R*delta_I, y0 = -delta_I. Thus |x| <= abs(delta_I)*sqrt(R²+L/C).
        """
        drop = self.load_max_a * self.resistance_max_ohm
        excursion = self.load_max_a * math.hypot(
            self.resistance_max_ohm,
            math.sqrt(self.inductance_max_h / self.capacitance_min_f),
        )
        static_min = self.source_min_v - drop
        static_max = self.source_max_v
        return {
            "max_dc_drop_v": drop,
            "static_min_v": static_min,
            "static_max_v": static_max,
            "max_step_excursion_from_final_equilibrium_v": excursion,
            "ideal_one_step_min_v": static_min - excursion,
            "ideal_one_step_max_v": static_max + excursion,
            "minimum_damping_ratio": self.resistance_min_ohm
            / (2 * math.sqrt(self.inductance_max_h / self.capacitance_min_f)),
            "minimum_undamped_natural_hz": 1
            / (2 * math.pi * math.sqrt(self.inductance_max_h * self.capacitance_max_f)),
            "maximum_undamped_natural_hz": 1
            / (2 * math.pi * math.sqrt(self.inductance_min_h * self.capacitance_min_f)),
            "hardware_validated": False,
        }


def comparison() -> dict[str, object]:
    """Candidate comparison. R/C/L/load boxes are proposed acceptance limits."""
    common = {
        "resistance_min_ohm": 0.68 * 0.99,
        "resistance_max_ohm": 0.68 * 1.01 + 0.025 + 0.025,
        "inductance_min_h": 0.8e-6,
        "inductance_max_h": 1.2e-6,
        "capacitance_min_f": 5e-6,
        "capacitance_max_f": 12e-6,
        "load_max_a": 0.015,
    }
    earlier = FixedSourceFilter(3.22, 3.38, **common)
    alternate = FixedSourceFilter(3.234, 3.333, **common)
    # Separate static assertions and recovery limits, not temporal supervisor guarantees.
    uv_assert_max = 3.3 * 0.96 * 1.007
    ov_assert_min = 3.3 * 1.04 * 0.993
    uv_recovery_max = uv_assert_max * 1.008
    ov_recovery_min = ov_assert_min * 0.992
    return {
        "scope": "fixed source, initially settled, a single load step, linear passive section only",
        "inputs_lt1763": asdict(earlier),
        "inputs_adp7102": asdict(alternate),
        "lt1763": earlier.bounds(),
        "adp7102": alternate.bounds(),
        "supervisor_static_only": {
            "uv_assert_max_v": uv_assert_max,
            "ov_assert_min_v": ov_assert_min,
            "uv_recovery_max_v": uv_recovery_max,
            "ov_recovery_min_v": ov_recovery_min,
        },
        "excluded": [
            "source ramp and regulation-loop dynamics",
            "repetitive load steps and unobserved coupled-node energy",
            "capacitor ESR and parasitics beyond the declared ideal RLC model",
            "supervisor detection timing and receiver ready state",
        ],
        "hardware_validated": False,
    }


if __name__ == "__main__":
    print(json.dumps(comparison(), indent=2, allow_nan=False))
