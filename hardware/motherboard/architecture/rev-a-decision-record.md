# Target B Rev A: full motherboard design entry

**Engineering proposal only. Not ready to print as a PCB, fabricate, or power.**

## Proposed first full-board platform

Use a module-based carrier, rather than routing undocumented desktop CPU,
GPU or DRAM interfaces in the first custom board. Keep CPU memory timing
internal to the compute module. Carry electrical boot, reset, flash/storage,
management, power and cooling on the motherboard, while one documented
electrical interface feeds a programmable bridge that terminates and frames
an independently testable optical payload link. The supported electrical
host interface and optical link are separate; neither transparent optical
PCIe nor optical DDR is claimed.

| Candidate | Verified starting point | Constraint |
| --- | --- | --- |
| [Raspberry Pi CM5](https://www.raspberrypi.com/products/compute-module-5/) | Supplier publishes a carrier reference design; PCIe Gen 2 x1 | Useful control-plane or fit prototype, insufficient for 32 Gb/s/direction host payload |
| [NVIDIA Jetson Orin NX](https://developer.nvidia.com/embedded/downloads/) | Supplier provides module/carrier design documentation and mechanical references | Candidate higher-bandwidth host; exact SKU, controller configuration, documented access, and thermals must be checked before selecting |
| [AMD FPGA optical reference](https://docs.amd.com/r/en-US/ds965-u50/Network-Interfaces) | U50 exposes a documented QSFP28 interface accepting optical modules or cables | A prior development platform, not a board BOM or a 32 Gb/s/lane match; do not claim the benchmark rate merely from aggregate connector bandwidth |

## Interface and physical gates

1. Freeze form factor and enclosure, exact compute module/bridge and protocol,
   local boot path, I/O and cooling requirements. Obtain legal vendor design
   documents; use their approved mechanical reference planes and footprints.
2. Review power supply size and sequencing, current limits, clocking/reset,
   service and debug access, thermals and emergency stop conditions. Prove
   boot and the electrical baseline before using the optical link as a
   required data path.
3. Select qualified optics and a known reference channel; independently
   review the optical budget at both receiver limits and verify any
   supported clocking and protocol training/ordering contract.
4. Create mechanical CAD for fit first. A printed fit model is not a PCB.
   Only after electrical, mechanical, optical and stack-up review should
   reviewed KiCad schematic, PCB, BOM and drawing progress toward CAM.
5. Have the fabricator review constraints and have a qualified team verify
   the first article. Record raw data and failures before marking any
   requirement validated.

Do not publish proprietary vendor CAD, pinouts, fabrication outputs, or
performance claims from the conceptual Blender visuals.
