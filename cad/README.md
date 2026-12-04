# Parametric engineering assembly — review candidate

© 2026 Kadhiravan EG. All Rights Reserved.
Editable native source: `source/prototype_assembly.py` using OpenCascade Python
bindings (OCP). Geometry and PCB share `hardware/prototype/design.json` and original
footprint definitions in `tools/generate_prototype.py`. Run with Python 3.12 and
`source/requirements.txt`; this does not require FreeCAD or commercial CAD.

Generated artifacts: assembled/exploded STEP with named colored solids, binary
GLB assemblies, PCB STL, SVG dimension/placement drawing. OpenCascade uses mm;
GLB export follows the writer's meter conversion (review units on import). Source
coordinates are right-handed XYZ with Z above the PCB and PCB XY values retained;
SVG plots PCB positive Y downward. Board origin is one corner, not the earlier
conceptual visualization's center. No claim of automatic scene synchronization
with the earlier full-board website is made.

The 80×50×1.6 board, mounting bores and purchased component body envelopes correspond
to the adapter design. Supported parts use verified package overall dimensions;
passive envelopes and standoffs are review assumptions. Optical latch/port details,
lead forming, solder fillets, mating cable envelopes and manufacturing fit are
not certified. `mechanical.json` checks BRep validity and body-body common volume;
intentional PCB attachments are excluded. No complete full-motherboard mechanical
assembly is justified until Target B components and interfaces are selected.

Reserve a clear 25-mm approach beyond the fiber edge, then apply the actual cable
manufacturer's minimum bend radius; this approach distance is an engineering
handling allowance, not a published optical alignment tolerance. Mounting hole
and board tolerances must be agreed with the fabricator. Independent sample fit,
connector access and optical insertion-loss repetition remain required.
