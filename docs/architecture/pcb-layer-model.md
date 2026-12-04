# Conceptual PCB layer explorer

| Layer | Display role | Outstanding physical question |
|---|---|---|
| Components | Packages, transceivers, fins and connector envelopes | Placement, assembly, thermals and electrical escape |
| Electrical signals | Retained management and comparison routes | Return paths, impedance, crosstalk and vias |
| Optical L1 | Processor / accelerator pathways | Loss, mode dimensions, bends and crossings |
| Optical L2 | Memory / storage pathways | Layer transitions, alignment and process |
| Power | Amber electrical supply routes | Plane impedance, current density and decoupling |
| Ground | Ground reference plane illustration | Continuity, shielding and optical compatibility |
| Bottom | Support substrate and conceptual mounting holes | Mechanical envelope and tolerances |

The assembled stack uses exaggerated vertical spacing and optical display widths.
Optical meshes are slightly lifted for legibility. Exploded mode separates layers
by signed order about the board center, moving components and their routes with
the relevant layer. Layer controls hide geometry and its labels/couplers together.
The bottom/reference planes are visual proxies, not material/process definitions.
Visible supply lines do not replace a power integrity or ground design.

The stack is not ready for fabrication. Material constants, solder masks, fiber
attachments, optical mode confinement, copper clearances, via escape, lamination,
thermal expansion and repairability remain unspecified. No validated ATX mounting
pattern is supplied. Scaling board dimensions rescales the illustration, including
hole positions; it does not establish mechanical compatibility.

Substrates are rendered translucent with edge outlines to make internal routes
inspectable. This display treatment does not claim that PCB materials are optically
transparent at any operating wavelength.
