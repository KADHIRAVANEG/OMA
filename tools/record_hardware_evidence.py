"""Summarize recorded native and analytical reports, with independent verdicts.

Does not itself run or replace ERC, DRC, firmware, HDL or mechanical checks.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = [
    "hardware/prototype/design.json",
    "hardware/prototype/schematics/oma_link_adapter.kicad_sch",
    "hardware/prototype/pcb/oma_link_adapter.kicad_pcb",
    "tools/generate_prototype.py",
    "tools/route_prototype.py",
    "cad/source/prototype_assembly.py",
    "firmware/include/oma_protocol.h",
    "firmware/src/oma_protocol.c",
    "firmware/src/mega2560.c",
    "firmware/tests/test_protocol.c",
    "firmware/Makefile",
    "tools/check_firmware.sh",
    "fpga/rtl/oma_prbs7.v",
    "fpga/testbench/tb_prbs7.v",
    "src/oma/engineering.py",
]
NATIVE_ANALYTICAL_REPORTS = [
    "docs/verification/erc.json",
    "docs/verification/drc.json",
    "photonics/link-budget/prototype-budget.json",
]
REPORTS = NATIVE_ANALYTICAL_REPORTS + [
    "docs/verification/firmware-host-test.txt",
    "docs/verification/firmware-build.txt",
]
RECORD = "docs/verification/artifact-evidence.json"


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate report field: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"Nonfinite report constant: {value}")


def _read_report(path: Path) -> dict:
    result = json.loads(
        path.read_text(), object_pairs_hook=_unique_fields, parse_constant=_reject_constant
    )
    if not isinstance(result, dict):
        raise ValueError(f"Report must be an object: {path.name}")
    return result


def _require_native_scope(report: dict, kind: str, source: str) -> None:
    if report.get("$schema") != f"https://schemas.kicad.org/{kind}.v1.json":
        raise ValueError(f"Unexpected {kind.upper()} report schema")
    if report.get("source") != source:
        raise ValueError(f"Unexpected {kind.upper()} report source")
    severities = report.get("included_severities")
    if (
        not isinstance(severities, list)
        or not all(isinstance(severity, str) for severity in severities)
        or len(set(severities)) != len(severities)
        or not {"error", "warning"}.issubset(severities)
    ):
        raise ValueError(f"{kind.upper()} must include error and warning severities")


def _validate_reference_window(root: Path, budget: dict) -> bool:
    """Recompute the reference verdict from the hashed A0 design parameters."""
    optical = _read_report(root / INPUTS[0])["optical"]
    keys = (
        "tx_min_dbm",
        "tx_max_dbm",
        "rx_min_dbm",
        "rx_max_dbm",
        "assumed_extra_loss_db",
        "assumed_reserve_db",
    )
    values = [optical[key] for key in keys]
    if not all(type(value) in (int, float) and math.isfinite(value) for value in values):
        raise ValueError("Reference optical parameters must be finite numbers")
    tx_lo, tx_hi, rx_lo, rx_hi, loss, reserve = (Fraction(str(value)) for value in values)
    if tx_lo > tx_hi or rx_lo > rx_hi or loss < 0 or reserve < 0:
        raise ValueError("Invalid reference optical parameters")

    received_lo, received_hi = tx_lo - loss, tx_hi - loss
    sensitivity, overload = received_lo - rx_lo, rx_hi - received_hi
    closed = min(sensitivity, overload) >= reserve
    min_loss = max(Fraction(0), tx_hi - rx_hi + reserve)
    max_loss = tx_lo - rx_lo - reserve
    exists = min_loss <= max_loss
    expected = {
        "optical_reference_budget": {
            "received_min_dbm": float(received_lo),
            "received_max_dbm": float(received_hi),
            "sensitivity_margin_db": float(sensitivity),
            "overload_margin_db": float(overload),
            "sensitivity_reserve_db": float(sensitivity - reserve),
            "overload_reserve_db": float(overload - reserve),
            "window_closed": closed,
        },
        "optical_reference_loss_window": {
            "min_total_added_loss_db": float(min_loss) if exists else None,
            "max_total_added_loss_db": float(max_loss) if exists else None,
            "nonnegative_window_exists": exists,
            "assumed_added_loss_meets_window": min_loss <= loss <= max_loss,
        },
    }
    for section, fields in expected.items():
        actual = budget[section]
        if not isinstance(actual, dict) or actual.keys() != fields.keys():
            raise ValueError(f"Incomplete optical reference section: {section}")
        for key, value in fields.items():
            observed = actual[key]
            if isinstance(value, float):
                # JSON numbers may use integer notation, but booleans are not numbers.
                agrees = (
                    type(observed) in (int, float) and math.isfinite(observed) and observed == value
                )
            else:
                agrees = type(observed) is type(value) and observed == value
            if not agrees:
                raise ValueError(f"Optical reference replay mismatch: {section}.{key}")
    return closed


def summarize(root: Path) -> dict:
    """Compute independent results; an absent or malformed report cannot pass."""
    erc, drc, budget = (_read_report(root / path) for path in NATIVE_ANALYTICAL_REPORTS)
    _require_native_scope(erc, "erc", "oma_link_adapter.kicad_sch")
    _require_native_scope(drc, "drc", "oma_link_adapter.kicad_pcb")
    if not erc["sheets"]:
        raise ValueError("ERC report must contain at least one sheet")
    if not all(isinstance(sheet["violations"], list) for sheet in erc["sheets"]):
        raise ValueError("ERC findings must be lists")
    native_checks = {
        "erc": [v for sheet in erc["sheets"] for v in sheet["violations"]],
        "drc": drc["violations"],
        "unconnected_items": drc["unconnected_items"],
        "schematic_parity": drc["schematic_parity"],
    }
    if not all(isinstance(v, list) for v in native_checks.values()):
        raise ValueError("Native report findings must be lists")
    window_closed = _validate_reference_window(root, budget)
    blockers = budget["release_blockers"]
    if not isinstance(window_closed, bool) or not isinstance(blockers, list):
        raise ValueError("Analytical report must explicitly state closure and blockers")
    if not all(isinstance(blocker, str) and blocker for blocker in blockers):
        raise ValueError("Release blockers must be nonempty descriptions")
    native_pass = not any(native_checks.values())
    return {
        "tool_execution": {
            "status": "Recorded reports present",
            "scope": "This summary does not execute tools or establish hosted CI status.",
        },
        "design_rule_checks": {
            "status": "PASS" if native_pass else "FAIL",
            "finding_counts": {key: len(findings) for key, findings in native_checks.items()},
            "scope": "Recorded native ERC/DRC and parity checks under the report configuration.",
        },
        "requirement_closure": {
            "status": "BLOCKED",
            "reference_optical_window_A05": "PASS" if window_closed else "FAIL",
            "scope": "Analytical screen only; physical acceptance and sign-offs remain open.",
            "analytical_release_blockers": blockers,
        },
        "hardware_validation": "Not available",
        "fabrication_release": "NOT RELEASED",
        "note": "No overall hardware PASS; native findings and laboratory gates are separate.",
        "inputs_sha256": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in INPUTS
        },
        "reports_sha256": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in REPORTS
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--refresh-verdicts",
        action="store_true",
        help="Summarize existing reports only if the recorded design inputs are unchanged.",
    )
    mode.add_argument(
        "--verify", action="store_true", help="Check the saved summary without editing."
    )
    args = parser.parse_args()
    report = summarize(ROOT)
    destination = ROOT / RECORD
    if args.refresh_verdicts or args.verify:
        previous = _read_report(destination)
        if previous["inputs_sha256"] != report["inputs_sha256"]:
            raise SystemExit("Design inputs changed; rerun the documented native checks.")
        if args.verify:
            if previous != report:
                raise SystemExit("Hardware evidence summary is stale or inconsistent.")
            return
        if "reports_sha256" in previous and previous["reports_sha256"] != report["reports_sha256"]:
            raise SystemExit("Native or analytical reports changed; rerun the documented checks.")
    # No success assertion on requirements: a recorded failure is valid evidence.
    destination.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
