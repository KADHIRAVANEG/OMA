# Ownership and dependencies

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Maintainer: Kadhiravan EG. OMA is publicly visible and proprietary.
No experimental motherboard or protocol compliance is claimed.

No third-party source code, diagrams, or datasets are vendored. Dependencies are
installed separately: NumPy (BSD-3-Clause), Pandas (BSD-3-Clause), Matplotlib
(Matplotlib/PSF-based license), NetworkX (BSD-3-Clause), PyYAML (MIT). These labels
are an inventory, not a substitute for reviewing the installed distributions'
license files before redistribution. Preserve their copyright, license and notice
files when redistributing dependencies. Development tools retain their respective
licenses. The OMA proprietary notice does not override third-party rights.

Sensitive or potentially patentable designs require maintainer disclosure review.
This foundation contains generic analytical models, not manufacturing details.

The visualization uses separately installed React / React DOM (MIT), Three.js
(MIT), React Three Fiber (MIT), Drei (MIT), Zustand (MIT), Vite (MIT) and Tailwind
CSS (MIT). Transitive packages and development tools have their own licenses.
`visualization/package-lock.json` records their exact installed inventory. No
commercial CAD, third-party motherboard artwork or user reference images are
included in exported application assets. Before distributing built bundles,
retain applicable dependency copyright and license notices, including transitive
packages; inspect installed package LICENSE/NOTICE files rather than relying
solely on this inventory. OMA source and original geometry remain proprietary.

Hardware iteration: original schematic symbols, footprints, routing code, CAD source,
firmware and HDL were authored for OMA. Manufacturer datasheets were consulted for
factual specifications; no vendor schematic artwork, CAD source or PDF is vendored.
References are in references/hardware-reference-register.md. The Arduino board is
a purchased external endpoint; its original schematic/PCB code is not copied.
KiCad (GPL), Icarus (GPL), AVR GCC (GPL with relevant runtime exceptions), avr-libc
and OpenCascade/OCP retain their own licenses; tools are installed separately and
not distributed as OMA source. Generated manufacturing release is not authorized.
Review dependency/runtime redistribution terms if binaries are shared later.
