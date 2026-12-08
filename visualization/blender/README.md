# OMA Blender showcase figures

Two original illustrations of the proposed hybrid optical/electrical architecture.
They are conceptual, not a hardware result or a manufacturing deliverable.

- **Exploded architecture** separates electronic endpoints, the proposed optical
  routing plane, and the electrical support plane.
- **Processor–accelerator link** illustrates the signal boundary: electrical
  payload at the ends, optical transport between proposed E/O interfaces, and
  a retained electrical power/control path. Colors indicate link types, not
  physical wavelengths. The cue arrows show two conceptual data directions,
  not a measured lane rate or a verified protocol.

The editable project is `oma-showcase.blend` (Blender 4.3.2). Both camera scenes
are in that file, and the scene collections separate the assembly, paths, and
annotations. The entire scene is procedurally created with native Blender
geometry, lighting, and fonts; no external graphical assets are required.

To regenerate the source project and full-size PNG renders:

```bash
blender -b -t 7 -P build_oma_figures.py -- --out ./output
```

Use `--skip-render` to generate only the editable project. Each PNG is 1600 ×
1080. The WebP derivatives are intended for a website preview; the PNGs are
appropriate as illustration sources. No benchmark number is encoded in any
figure.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

Export the exploded geometry for the interactive website with:

```bash
blender -b oma-showcase.blend -P export_web_model.py -- ../public/figures/oma-exploded.glb
```

The exported GLB excludes the studio, annotations, and cameras. It is an
illustration for rotation and inspection, not measured or manufacturable CAD.

## Raspberry Pi-based carrier view

The second web model illustrates one possible OMA carrier around the Compute Module 5.
Only the board outline and hole locations match the reference envelope; all component
positions and optical expansion blocks are conceptual. First build the nominal fit
gauge from [its source](../../cad/cm5-fit/README.md), then open that generated Blender
file and run `build_cm5_showcase.py` with the desired output folder after `--`.
