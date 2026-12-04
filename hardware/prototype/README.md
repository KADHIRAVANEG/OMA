# Target A optical adapter A0 — design review candidate

© 2026 Kadhiravan EG. All Rights Reserved. **NOT FOR FABRICATION OR ASSEMBLY RELEASE.**

Two identical 80×50-mm adapters connect two purchased Arduino Mega 2560 Rev3 UART
endpoints via two crossed HFBR-RNS001Z POF cables. Optical devices HFBR-1521Z and
HFBR-2521Z, SN75451BP driver and R-78E5.0-0.5 regulator are sourced from documented
families. No CPU socket, laser fabrication, custom TIA, FPGA pinout or DDR bridge
is invented. Schematics and PCB are real editable KiCad files, not presentation
meshes. The circuit is an original generic adaptation of published device interfaces,
not copied manufacturer artwork. Link power closure remains a release blocker.

- Open `schematics/oma_link_adapter.kicad_pro` in KiCad 10 for the circuit.
- Open `pcb/oma_link_adapter.kicad_pro` for routed layout and filled copper zones.
- `design.json` is the generation/coordinate register; BOM is in `bom/adapter.csv`.
- Shared source generators live under `tools/`; CAD source is `cad/source`.
- The PCB directory schematic is a symlink to the authoritative schematic, enabling
  parity checking. Keep that link intact; use absolute CLI paths for parity.

Local footprint/symbol libraries are original. Drawings/pinouts for main devices
were reviewed; every fitted footprint still requires independent supplier/sample
review. Passive body boxes are conservative review envelopes rather than vendor
CAD. The 51-ohm resistor needs lead-forming review before soldering; axial pitch is
not automatically approved by DRC. Retaining optical pins 5/8 and open transmitter
pins 3/4 have isolated no-connect nets and no traces, never common ground.

The PCB has 0.30-mm routing, 0.25-mm minimum design clearance, two electrical copper
layers, M3 clearance holes and six probe pads. Ground fill uses thermals; +5-V fill
uses solid pad connections after a starved thermal island was found. The solid
power connections require solder heat/process review. This is not a controlled-
impedance design; 250-kbaud UART is the selected payload interface. No differential
pair exists in this prototype, so none is fabricated merely to satisfy a checklist.

9–12-V current-limited bench input passes a series Schottky diode to the fixed
5-V module. No custom switching controller or safety-rated power supply is designed.
The module's typical regulation does not prove rail limits; measure at load. USB
powers each endpoint separately. No 5-V cross-connection or live UART hot-plug is
permitted. External supply current limiting and module short-circuit protection
are required; no unverified onboard fuse or autonomous sequencer is claimed.

Do not run generators after hand-editing native files without reconciling edits:
regeneration intentionally overwrites this generated design from its source register.
A valid rerun is generate → route → ERC → zone refill/DRC with parity → CAD → report.
No generator exports Gerbers, drill or pick-and-place files.
