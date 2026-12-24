#!/bin/sh
# Copyright © 2026 Kadhiravan EG. All Rights Reserved.
# Run from repository root, with KiCad 10 / AVR tools / Icarus on PATH.
set -eu
root=$(pwd)
kicad_cli=${OMA_KICAD_CLI:-kicad-cli}
"$kicad_cli" sch erc "$root/hardware/prototype/schematics/oma_link_adapter.kicad_sch" --format json --output "$root/docs/verification/erc.json" --exit-code-violations
"$kicad_cli" sch export netlist "$root/hardware/prototype/schematics/oma_link_adapter.kicad_sch" --format kicadxml --output "$root/docs/verification/prototype.net.xml"
"$kicad_cli" pcb drc "$root/hardware/prototype/pcb/oma_link_adapter.kicad_pcb" --format json --output "$root/docs/verification/drc.json" --schematic-parity --refill-zones --save-board --exit-code-violations
make -C firmware test
make -C firmware avr
if [ -n "${OMA_IVERILOG_LIBDIR:-}" ]; then
  iverilog -B "$OMA_IVERILOG_LIBDIR" -g2012 -s tb_prbs7 -o /tmp/oma-hardware-prbs.vvp fpga/rtl/oma_prbs7.v fpga/testbench/tb_prbs7.v
else
  iverilog -g2012 -s tb_prbs7 -o /tmp/oma-hardware-prbs.vvp fpga/rtl/oma_prbs7.v fpga/testbench/tb_prbs7.v
fi
vvp /tmp/oma-hardware-prbs.vvp
python -m oma.engineering hardware/prototype/design.json --output photonics/link-budget/prototype-budget.json
cad_python=${OMA_CAD_PYTHON:-python}
"$cad_python" cad/source/prototype_assembly.py
"$cad_python" cad/source/verify_step.py
python tools/record_hardware_evidence.py
python -m pytest -q
printf '%s\n' "Tool execution: PASS (scheduled commands completed; not a hardware validation verdict)"
printf '%s\n' "See docs/verification/artifact-evidence.json for independent design-rule, requirement, validation and release verdicts."
