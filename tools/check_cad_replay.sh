#!/bin/sh
# Copyright © 2026 Kadhiravan EG. All Rights Reserved.
# Review geometry only; regeneration overwrites tracked CAD artifacts.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
cad_python=${OMA_CAD_PYTHON:-python}
# Detect an invalid committed artifact before replacing it.
"$cad_python" cad/source/verify_step.py
"$cad_python" cad/source/verify_glb.py
"$cad_python" cad/source/prototype_assembly.py
"$cad_python" cad/source/verify_step.py
"$cad_python" cad/source/test_step_readback.py
"$cad_python" cad/source/verify_glb.py
