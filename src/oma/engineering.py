"""Prototype engineering calculations, separate from hypothetical board scenarios.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Optical extrema apply only under the reference datasheet conditions.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from fractions import Fraction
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
        if not all(not isinstance(v, bool) and math.isfinite(v) for v in values):
            raise ValueError("Optical budget inputs must be finite")
        if self.tx_min_dbm > self.tx_max_dbm or self.rx_min_dbm > self.rx_max_dbm:
            raise ValueError("Power minima must not exceed maxima")
        if self.additional_loss_db < 0 or self.reserve_db < 0:
            raise ValueError("Loss and reserve must be nonnegative")

    def margins(self) -> dict[str, float | bool]:
        # Compare the stated decimal endpoints, not rounded binary-float differences.
        tx_min, tx_max, rx_min, rx_max, loss, reserve = (
            Fraction(str(value)) for value in asdict(self).values()
        )
        low = tx_min - loss
        high = tx_max - loss
        sensitivity = low - rx_min
        overload = rx_max - high
        return {
            "received_min_dbm": float(low),
            "received_max_dbm": float(high),
            "sensitivity_margin_db": float(sensitivity),
            "overload_margin_db": float(overload),
            "sensitivity_reserve_db": float(sensitivity - reserve),
            "overload_reserve_db": float(overload - reserve),
            "window_closed": min(sensitivity, overload) >= reserve,
        }

    def reference_loss_window(self) -> dict[str, float | bool | None]:
        """Allowable total loss added after the stated transmitter reference plane."""
        tx_min, tx_max, rx_min, rx_max, loss, reserve = (
            Fraction(str(value)) for value in asdict(self).values()
        )
        lower = max(Fraction(0), tx_max - rx_max + reserve)
        upper = tx_min - rx_min - reserve
        feasible = lower <= upper
        return {
            "min_total_added_loss_db": float(lower) if feasible else None,
            "max_total_added_loss_db": float(upper) if feasible else None,
            "nonnegative_window_exists": feasible,
            "assumed_added_loss_meets_window": lower <= loss <= upper,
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
    # The A0 design register contains assumptions, not a qualified drive range
    # or measured optical powers. Closing the reference window cannot release it.
    reference = budget.margins()
    blockers = [
        "60-mA optical guarantees do not cover the full resistor-driven current range",
        "Footprints, rail tolerance and endpoint levels need independent review",
        "No procurement, physical assembly or measured operation",
    ]
    if not reference["window_closed"]:
        blockers.insert(0, "Short-link receiver overdrive/sensitivity window is not closed")
    return {
        "status": "Analytically checked",
        "optical_reference_budget": reference,
        "optical_reference_loss_window": budget.reference_loss_window(),
        "optical_drive_evidence_gate": {
            "datasheet_reference_current_a": optical["reference_current_a"],
            "datasheet_drive_range_qualified": False,
            "optical_power_window_qualified": False,
            "reason": (
                "The A0 resistor estimate uses diode limits specified at one drive current; "
                "neither it nor a passing reference loss calculation qualifies "
                "actual optical power."
            ),
        },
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
        "release_blockers": blockers,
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
