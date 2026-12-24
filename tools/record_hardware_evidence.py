"""Summarize recorded native and analytical reports, with independent verdicts.

Does not itself run or replace ERC, DRC, firmware, HDL or mechanical checks.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

import argparse
import hashlib
import json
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


def summarize(root: Path) -> dict:
    """Compute independent results; an absent or malformed report cannot pass."""
    erc, drc, budget = (json.loads((root / path).read_text()) for path in NATIVE_ANALYTICAL_REPORTS)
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
    window_closed = budget["optical_reference_budget"]["window_closed"]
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
        previous = json.loads(destination.read_text())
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
