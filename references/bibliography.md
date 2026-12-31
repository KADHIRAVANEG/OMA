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

Verified contextual optical-system sources (24 December 2026 IST):
- Alan F. Evans, JLT 44 (16), 7158–7164 (2026), [publisher tables III and IV](https://opg.optica.org/jlt/abstract.cfm?uri=jlt-44-16-7158); model comparisons, not board-level measurements.
- S. Amiralizadeh et al., ECOC 2025, [DOI 10.1109/ECOC66593.2025.11263202](https://doi.org/10.1109/ECOC66593.2025.11263202); indexed author-paper power and optical characterization sections, not matched energy per delivered bit.

See [the OMA power-boundary analysis](../docs/research/optical-power-boundaries.md).
These sources do not resolve the board-waveguide, electrical-channel or
matched endpoint-calibration TODOs above.

Verified contextual transmitter source (31 December 2026 IST):
- T. Pannier et al., "56-Gb/s 3D-integrated silicon optical transmitter based on
  micro-transfer printing," Optics Express 34(11), 20833-20842 (2026),
  [DOI 10.1364/OE.586228](https://doi.org/10.1364/OE.586228);
  [university publication record](https://biblio.ugent.be/publication/01KV57YYEMBWVC70WYMY0EZ9VD).
  Section 4 separates driver and heater power at the reported line rate;
  the [prior-art boundary review](../docs/research/contribution-discriminator.md#prior-art-versus-the-current-contribution)
  records the measured transmitter subtotal and receive-side oscilloscope
  equalization. This does not calibrate a matched copper/optical system.

Verified contextual coupling source (31 December 2026 IST):
- S. Sudo et al., "Development of a High-Efficiency, Wide-Temperature-Range
  Optical Coupling Structure for CPO Modules," ECTC 2026, pp. 642-647,
  [DOI 10.1109/ECTC51846.2026.00109](https://doi.org/10.1109/ECTC51846.2026.00109).
  Publisher abstract reviewed; detailed exposure table not accessed.
  See the [temperature-specific evidence boundary](../docs/research/board-optics-evidence-boundaries.md#temperature-specific-coupling-and-error-exposure).
