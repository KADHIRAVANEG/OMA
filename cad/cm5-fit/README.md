# OMA CM5 carrier, revision A entry

**Prototype direction, not a functional PCB or fabrication release.**

A Raspberry Pi Compute Module 5 provides a working CPU, RAM and boot storage
(eMMC-equipped module recommended initially). Build an original OMA carrier
around it, retaining the official CM5IO as the boot, power and mechanical
reference. Do not cut traces or try to replace existing copper nets with fiber.

## Electrical implementation boundary

1. Bench the unmodified CM5IO with an enclosed, standards-compliant Gigabit
   Ethernet media converter and optical link. This checks traffic, power and loss
   measurement before fabricating a custom board.
2. For the custom carrier, keep an electrical management/boot path. Reserve
   space at the carrier edge for a documented PCIe-to-fiber Ethernet controller
   or a replaceable optical daughterboard. Exact controller, optical module,
   keepouts, rail and thermal constraints are not selected.
3. The CM5 already exposes copper PHY outputs, not an SFP host SerDes.
   Its one PCIe Gen 2 lane is a host expansion boundary, not 32 Gb/s.
   Use module eMMC for boot if PCIe is occupied; no unqualified passive split.
4. Compare copper and optical paths at the same Gigabit Ethernet traffic and
   reach, report end-to-end and transport-only power separately, and include
   converter/module power and idle states. This is a separate prototype from
   OMA's 32 Gb/s-per-direction analytical sensitivity study.

## Printable fit gauge

The original mesh reproduces the nominal **160 × 90 × 1.6 mm** CM5IO rev 2
board envelope, **3.5 mm** corner radius and eight **2.7 mm** bare-board
mounting clearances. Coordinates use the board's lower-left corner after
changing KiCad Y-down to Y-up. It has no components, connectors or optical
mount geometry. Use it only to check the flat board envelope and hole alignment
on a real chassis, printed at 100% in millimeters. Verify the actual printed
hole diameter and enclosure clearances. It is not an electrically functional
part, structural/thermal qualification, or a drawing for a PCB fabricator.

Before printing the full gauge, the separate [44 x 12 mm hole coupon](../../docs/mechanical/CM5-HOLE-COUPON.md)
allows nominal through-hole clearance trials on a small print. The coupon is
not a dimensional calibration or full-board fit certificate.

Generate the STL and Blender source with Blender 4.3.2:

```sh
blender -b -P build_fit_plate.py -- ./output
```

The Blender 4.3.2 factory-startup regeneration produces the committed
89,484-byte STL (SHA-256
`15ca6931affed26bf3f7e32a869f1560a56ee5b0131260ff296c0f21839f23c8`).
Independent STL readback checks 1,788 triangles, one connected surface,
two opposite-oriented faces per edge, Euler characteristic -14, and
nine closed boundary loops (one perimeter and eight distinct openings)
on each flat face. Signed volume is about 22,949.9219 mm3, in agreement
with the nominal faceted outline and eight polygonal holes, without
relying on stored STL normals. This is geometric solid volume, not an
estimate of material usage or slicer performance. An inverted shell or
single reversed triangle retains the earlier bottom-face dimensional
checks but fails the stronger winding checks. Run
`pytest -q tests/test_cm5_orientation.py`. No printer or chassis was
available to verify a physical fit.

Sources: [CM5 design and electrical requirements](https://www.raspberrypi.com/documentation/computers/compute-module.html),
[CM5IO rev 2 KiCad reference](https://pip.raspberrypi.com/categories/1098-cm5), and
[CM5IO product details](https://www.raspberrypi.com/products/compute-module-5-io-board/).
The reference archive SHA-256 is
`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`.
This repository contains no copied vendor schematic, layout, or STEP model.

For a candidate chassis, use the [mounting-pitch rejection screen](../../docs/mechanical/CM5-MOUNT-PITCH-SCREEN.md)
to identify spacing conflicts before printing the full gauge. For actual prints,
record single-hole passage separately from the
[outer hole-form bound](../../docs/mechanical/CM5-MOUNT-PITCH-SCREEN.md#a-passing-round-plug-is-not-a-hole-form-measurement);
plug size alone cannot establish lateral clearance.

Before any chassis trial, print the [true-size orientation card](../../docs/mechanical/OMA-CM5-R2-ORIENTATION-CARD.pdf)
and fix the top face, front connector edge and asymmetric corner. Four
unlabelled case mounts can coincide under a wrong pose; the
[orientation and pitch guide](../../docs/mechanical/CM5-MOUNT-PITCH-SCREEN.md#orientation-is-a-separate-gate)
explains the rejection control. No geometry or physical qualification changed.

For a later supervised unpowered fit, use the [blank four-post evidence record](../../docs/mechanical/OMA-CM5-R2-FIT-RECORD.pdf)
to retain actual centers, bounds and evidence IDs separately from the
orientation, individual hole passage and all-post seating observations.
It contains no assumed measurements or physical clearance verdict.

For an installed module and enclosure, independently check the
[vertical-clearance evidence](../../docs/mechanical/CM5-VERTICAL-CLEARANCE.md).
The two documented connector stacks trade underneath clearance against
above-module room; the flat gauge cannot establish either.

For the USB-C power access opening, check the
[reference connector identity and mating datum](../../docs/mechanical/CM5-USB-C-MATING.md).
The nominal footprint model and the component identity fields differ;
the flat gauge cannot certify a fully seated cable.


For a future M.2 optical daughterboard, the [retention and mechanical service
review](../../docs/mechanical/CM5-M2-RETENTION.md) separates the four
reference card-retention positions from the stock carrier case posts.
The original flat gauge does not qualify installed card or fiber access.
