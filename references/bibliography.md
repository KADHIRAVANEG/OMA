# Reference register

No published hardware parameter is used by the six default scenarios.

| Reference TODO | Required verification | Intended use |
|---|---|---|
| Board-level polymer/glass optical waveguide measurement paper | Primary publication, DOI if present, length, wavelength, bend/coupling conditions | Loss calibration |
| Photonic transmitter/receiver characterization | Primary datasheet/paper, electrical power scope, rate and temperature | Conversion latency and power |
| PCB electrical channel characterization | Stack, impedance, frequency and equalizer configuration | Electrical attenuation model |
| Optical I/O and WDM prior art | Original publications, claims and measured configurations | Prior-art boundaries |
| ATX mechanical specification | Official revision and dimension/mounting tables | Future mechanical envelope |
| Protocol standards | Authorized PCIe/DDR documents and specific clauses | Future bridge requirements |

Verified software implementation references (accessed 2026-12-04):
- React Three Fiber installation: https://r3f.docs.pmnd.rs/getting-started/installation
  React 19 pairs with Fiber 9. This is software guidance, not hardware evidence.
- Three.js API / GLTFExporter: https://threejs.org/docs/
  Used as exporter API guidance. Installed package types and browser tests verify behavior.

No copied diagrams, third-party CAD models, research datasets or source code are
included. Dependency notices are inventoried separately in NOTICE.md.

The hardware phase adds verified device/interface references in
[hardware-reference-register.md](hardware-reference-register.md). The original
advanced optical-I/O/embedded-waveguide research TODOs remain unresolved; the
published low-rate LED link is not evidence for processor, DDR, WDM or embedded
photonic PCB feasibility.
