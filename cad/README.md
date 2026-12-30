# Parametric engineering assembly - review candidate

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


## STEP interchange readback

In the isolated Python 3.12 CAD environment, execute:

```sh
python cad/source/verify_step.py
python cad/source/test_step_readback.py
```

The readback compares all 20 solids in each file with reviewed geometric
signatures, independent of their enumeration order. For the PCB it uses
board dimensions and bore locations from design.json and the analytical
volume after removing four through-holes. The 15 component body bounds
and volumes come from mechanical.json; exploded bodies are translated
20 mm upward. The four support dimensions and annular volumes follow the
existing 6 mm OD/height and 3.2 mm ID review geometry. The actual STEP
geometry supplies the bounds, integrated volume and cylindrical surface
axes/radii, not the GLB mesh. Coordinates and volume use absolute numerical
thresholds of 0.00001 mm and 0.0001 mm3, not tolerances for fabrication.

The older valid-BRep-and-count check accepted both controlled mismatches:

| Actual STEP negative | Still valid, 20 solids | Stronger result |
|---|---|---|
| Exploded file read as assembled | Yes | Reject shifted component placement |
| First PCB bore shifted 0.25 mm | Yes, same PCB bounds and volume | Reject shifted cylinder axis |

The second negative is actually exported and read through STEP in a
temporary directory. It preserves the other 19 solids and the original
bore radius; the count, volume and extents alone cannot detect the
displaced center. CI verifies the committed STEP files, regenerates
the assembly from source, then checks the fresh exports and negative
controls. The signatures do not prove complete geometric equivalence,
individual CAD labels, material properties, supplier geometry, mating
clearance, physical print accuracy or production readiness.
