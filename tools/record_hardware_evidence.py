"""Record exact inputs after the documented native checks have been rerun.

Does not itself run or replace ERC, DRC, firmware, HDL or mechanical validation.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
inputs = [
    "hardware/prototype/design.json",
    "hardware/prototype/schematics/oma_link_adapter.kicad_sch",
    "hardware/prototype/pcb/oma_link_adapter.kicad_pcb",
    "tools/generate_prototype.py",
    "tools/route_prototype.py",
    "cad/source/prototype_assembly.py",
    "firmware/include/oma_protocol.h",
    "firmware/src/oma_protocol.c",
    "firmware/src/mega2560.c",
    "fpga/rtl/oma_prbs7.v",
    "fpga/testbench/tb_prbs7.v",
    "src/oma/engineering.py",
]
erc = json.loads((ROOT / "docs/verification/erc.json").read_text())
drc = json.loads((ROOT / "docs/verification/drc.json").read_text())
assert not any(sheet["violations"] for sheet in erc["sheets"])
assert not any(drc[key] for key in ["violations", "unconnected_items", "schematic_parity"])
report = {
    "status": "Design-rule checked",
    "hardware_validation": "Not available",
    "note": "Hashes guard stale evidence; native reports and laboratory gates are separate.",
    "inputs_sha256": {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in inputs
    },
}
(ROOT / "docs/verification/artifact-evidence.json").write_text(json.dumps(report, indent=2) + "\n")
