"""Check the review register without mistaking connectivity for electrical validation."""

import argparse
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

REGISTER = Path(__file__).with_name("interface-review.json")
EXPECTED_PINS = {
    "U1": set(range(1, 15)),
    "U2": set(range(1, 6)),
    "TX1": {1, 2, 3, 4, 5, 8},
    "RX1": {1, 2, 3, 4, 5, 8},
    **{f"R{i}": {1, 2} for i in range(1, 7)},
    **{f"C{i}": {1, 2} for i in range(1, 8)},
    "L1": {1, 2},
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check(register: dict[str, Any]) -> dict[str, object]:
    """Independent symbolic continuity and conditional arithmetic checks."""
    require(register["status"] == "REVIEW_ONLY_NOT_FOR_FABRICATION", "invalid status")
    require(
        register["release_ready"] is False and register["hardware_tested"] is False,
        "review data cannot promote release or claim hardware tests",
    )
    require(
        set(register["gates"])
        == {
            "rail_and_off_isolation_review",
            "schematic_layout_footprint_review",
            "electrical_levels_and_idle_reset",
            "drive_current_and_peaking",
            "optical_dynamic_budget",
            "paired_uart_trial",
        }
        and all(value == "OPEN" for value in register["gates"].values()),
        "required A1 gates must remain open",
    )
    require(len(register["external_boundaries_unresolved"]) == 4, "missing boundary hold")
    require(set(register["parts"]) == set(EXPECTED_PINS), "part set changed")
    pins = {}
    for net, nodes in register["nets"].items():
        require(len(nodes) >= 2, f"isolated net: {net}")
        for node in nodes:
            require(node not in pins, f"pin connected twice: {node}")
            pins[node] = net
    expected_nodes = {f"{part}.{pin}" for part, numbers in EXPECTED_PINS.items() for pin in numbers}
    require(set(pins) == expected_nodes, "pin inventory mismatch")
    # Explicit intended groups, independent of the data register.
    groups = {
        "LOCAL_3V3": "U1.1 U1.4 U1.10 U1.13 U1.14 R1.1 R2.1 R3.1 C2.1 C3.1",
        "LOCAL_5V": "U2.5 L1.1 C4.1 C7.1 R4.1 R5.1 R6.1",
        "SIGNAL_GND": "U1.7 U2.3 TX1.3 TX1.4 RX1.2 RX1.4 C2.2 C3.2 C4.2 C5.2 C6.2 C7.2",
        "LOCAL_CHASSIS_GND": "TX1.5 TX1.8 RX1.5 RX1.8",
        "UART_TX_BOUNDARY": "U1.2 R4.2",
        "TX_INVERTED": "U1.3 U1.5 U1.9 U1.12",
        "LED_CATHODE": "U1.6 U1.8 U1.11 TX1.2 R1.2",
        "LED_ANODE": "TX1.1 R2.2 C1.2",
        "PEAK_BRANCH": "R3.2 C1.1",
        "RX_FILTERED_5V": "L1.2 RX1.3 C5.1 C6.1",
        "RX_TTL": "RX1.1 U2.2",
        "RX_ENABLE_N": "U2.1 R5.2",
        "UART_RX_BOUNDARY": "U2.4 R6.2",
    }
    require(
        set(register["nets"]) == set(groups)
        and all(set(register["nets"][net]) == set(nodes.split()) for net, nodes in groups.items()),
        "review net group changed",
    )
    require(set(register["default_dnp"]) == {"R1", "R3", "C1"}, "peaking default changed")
    s = register["screen"]
    require(
        register["uart_baud"] == 250000
        and s["tx_dc_reference_ma"] == 10
        and s["tx_5mbaud_guarantee_requires_peak_gt_ma"] == 20,
        "incorrect reference point or dynamic-rate condition",
    )

    def d(value: object) -> Decimal:
        return Decimal(str(value))

    rail_lo, rail_hi = map(d, s["tx_rail_v"])
    vf_lo, vf_hi = map(d, s["tx_led_vf_v_specified_3_to_30ma"])
    gate_lo, gate_hi = map(d, s["tx_gate_drop_v_screen"])
    resistor = d(s["r2_screen_ohm"])
    tol = d(s["r2_screen_relative_tolerance"])
    # This is a screening calculation, not an LED I-V corner model; if the result
    # leaves the datasheet voltage row's range, the inference is out of scope.
    lower_ma = 1000 * (rail_lo - vf_hi - gate_hi) / (resistor * (1 + tol))
    upper_ma = 1000 * (rail_hi - vf_lo - gate_lo) / (resistor * (1 - tol))
    require(
        Decimal(0) <= lower_ma < Decimal(3) and upper_ma > Decimal(10),
        "reference DC screen no longer matches its documented limitation",
    )
    tx_lo, tx_hi = map(d, s["tx_dc_reference_output_dbm"])
    rx_lo, rx_hi = map(d, s["rx_input_dbm"])
    bright = rx_hi - tx_hi
    weak = tx_lo - rx_lo
    require(bright == 4 and weak == 13, "incorrect 10 mA reference margin")
    require(d(s["tx_30ma_output_dbm"][1]) - rx_hi == 1, "30 mA bright corner changed")

    return {
        "status": "review_register_consistent_not_hardware_validated",
        "connected_component_pins": len(pins),
        "dc_current_screen_ma": [float(lower_ma), float(upper_ma)],
        "dc_current_screen_crosses_below_vf_specification": lower_ma < 3,
        "reference_dc_margin_db": {"bright": float(bright), "weak": float(weak)},
        "rx_to_buffer_static_margin_v": {
            "low": float(d(s["buffer_in_lo_max_v"]) - d(s["rx_ttl_out_lo_max_v"])),
            "high": float(d(s["rx_ttl_out_hi_min_v"]) - d(s["buffer_in_hi_min_v"])),
        },
        "release_ready": False,
        "open_gates": list(register["gates"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path, nargs="?", default=REGISTER)
    args = parser.parse_args()
    try:
        data = json.loads(args.register.read_text(encoding="utf-8"))
        result = check(data)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"A1 review register: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
