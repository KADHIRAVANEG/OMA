"""Prototype engineering calculations, separate from hypothetical board scenarios.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Optical extrema apply only under the reference datasheet conditions.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class OpticalBudget:
    tx_min_dbm: float
    tx_max_dbm: float
    rx_min_dbm: float
    rx_max_dbm: float
    additional_loss_db: float
    reserve_db: float

    def __post_init__(self) -> None:
        values = asdict(self).values()
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Optical budget inputs must be finite")
        if self.tx_min_dbm > self.tx_max_dbm or self.rx_min_dbm > self.rx_max_dbm:
            raise ValueError("Power minima must not exceed maxima")
        if self.additional_loss_db < 0 or self.reserve_db < 0:
            raise ValueError("Loss and reserve must be nonnegative")

    def margins(self) -> dict[str, float | bool]:
        low = self.tx_min_dbm - self.additional_loss_db
        high = self.tx_max_dbm - self.additional_loss_db
        sensitivity = low - self.rx_min_dbm
        overload = self.rx_max_dbm - high
        return {
            "received_min_dbm": low,
            "received_max_dbm": high,
            "sensitivity_margin_db": sensitivity,
            "overload_margin_db": overload,
            "sensitivity_reserve_db": sensitivity - self.reserve_db,
            "overload_reserve_db": overload - self.reserve_db,
            "window_closed": min(sensitivity, overload) >= self.reserve_db,
        }


def zero_error_upper_bound(bits: int, confidence: float = 0.95) -> float:
    """Exact one-sided binomial bound for zero observed errors; excludes erasures."""
    if isinstance(bits, bool) or not isinstance(bits, int) or bits <= 0:
        raise ValueError("Evaluated bit count must be a positive integer")
    if not 0 < confidence < 1:
        raise ValueError("Confidence must lie strictly between 0 and 1")
    return -math.expm1(math.log1p(-confidence) / bits)


def report(design: dict[str, object]) -> dict[str, object]:
    """Concrete adapter checks; all estimated quantities retain their provenance."""
    optical = design["optical"]
    if not isinstance(optical, dict):
        raise ValueError("Missing optical parameters")
    budget = OpticalBudget(
        optical["tx_min_dbm"],
        optical["tx_max_dbm"],
        optical["rx_min_dbm"],
        optical["rx_max_dbm"],
        optical["assumed_extra_loss_db"],
        optical["assumed_reserve_db"],
    )
    resistor_min = 51 * 0.95
    resistor_max = 51 * 1.05
    current_max = (5.25 - 1.45) / resistor_min
    current_min = (4.75 - 2.02 - 0.5) / resistor_max
    current_nominal = (5 - 1.67 - 0.25) / 51
    current_report = {
        "min_a": current_min,
        "nominal_a": current_nominal,
        "max_a": current_max,
        "worst_resistor_power_w": current_max**2 * resistor_min,
        "resistor_rating_w": 0.5,
        "dc_limit_a": 0.08,
        "current_below_limit": current_max < 0.08,
        "status": (
            "Analytically checked; diode voltage limits are specified at 60 mA, "
            "so this screening bound requires measured current validation"
        ),
    }
    return {
        "status": "Analytically checked",
        "optical_reference_budget": budget.margins(),
        "led_resistor_screen": current_report,
        "uart": {
            "baud": 250000,
            "bits_per_wire_byte": 10,
            "payload_bytes": 64,
            "frame_bytes": 74,
            "ideal_payload_bps": 250000 * 0.8 * 64 / 74,
            "serialization_s": 74 * 10 / 250000,
        },
        "zero_errors_3000000_bits_95pct_upper_ber": zero_error_upper_bound(3000000),
        "zero_errors_3000000000_bits_95pct_upper_ber": zero_error_upper_bound(3000000000),
        "power_screen": {
            "assumed_5v_current_a": 0.175,
            "assumed_regulator_efficiency": 0.8,
            "assumed_input_power_w": 5 * 0.175 / 0.8 + 0.02,
            "status": "Proposed conservative estimate; must measure",
        },
        "release_blockers": [
            "Short-link receiver overdrive window is not closed",
            "60-mA optical guarantees do not cover the full resistor-driven current range",
            "Footprints, rail tolerance and endpoint levels need independent review",
            "No procurement, physical assembly or measured operation",
        ],
        "loss_accounting": (
            "Transceiver coupling included in manufacturer reference; "
            "additional_loss_db is an explicit allowance, not measured loss."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report(json.loads(args.design.read_text()))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
