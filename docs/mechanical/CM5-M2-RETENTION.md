# CM5 M.2 retention and mechanical service boundary

**Reference geometry only.** No optical bridge card has been selected,
no socket or standoff inspected, and no new PCB, enclosure or hardware
release is implied. The existing flat OMA fit gauge does not model
these local components.

## What the reference carrier actually exposes

The [official CM5IO documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html#compute-module-5-io-board)
lists four M-key card form factors (2230, 2242, 2260 and 2280).
[CM5IO datasheet RP-008182-DS-3, section 4.1](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf#page=8)
also requires a compatible driver. The host is one supported Gen 2 lane,
as explained in the [bridge interface review](../interfaces/CM5-PCIE-BRIDGE-BOUNDARY.md).
Form factor, signal compatibility and application service are independent.

The [official CM5IO revision 2 design archive](https://pip.raspberrypi.com/categories/1098-design-files)
was checked against the same pinned SHA-256 used for the fit gauge:

`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`

In its PCB file J4 is the M-key socket footprint. Its component fields
identify MTSSD03-67MSW337 and its model has that name. The BOM groups J4
under the generic socket rather than a separately specified retainer.
The footprint origin is (226.5,152.5) mm with rotation 180 degrees in
the KiCad top-view frame. This is a placement datum, **not the card
mating face**. In the OMA nominal board frame x=X-79 and y=160-Y, J4's
origin is (147.5,7.5) mm.

| Source footprint feature | Form-factor label | Local offset from J4 along OMA +Y (mm) | Nominal board-frame center (mm) |
| --- | --- | ---: | --- |
| M1 | 2230 | 28.25 | 147.5, 35.75 |
| M2 | 2242 | 40.25 | 147.5, 47.75 |
| M3 | 2260 | 58.25 | 147.5, 65.75 |
| M4 | 2280 | 78.25 | 147.5, 85.75 |

These are four grounded plated through-pad centers (5.8 mm nominal
pad diameter, 3.7 mm nominal drill in the design), not the four
chassis mounting posts, not a prescription for fastener diameter and
not evidence of the installed retainer height or underside clearance.
The retention-center increments are 12, 18 and 20 mm. They do not
establish the card's insertion depth or its actual installed outline.

The last pad's center is 4.25 mm from the rear board edge, so its
nominal pad circle has 1.35 mm rear-edge spacing. The footprint's
printed side guide lines are 11.5 mm either side of J4's centerline;
the right-hand one falls at x=159 mm, 1 mm from the carrier edge.
Those are layout facts, not physical gaps, case clearances or a
transferable connector/board tolerance. No vendor CAD files or
models are redistributed.

## Gate any future optical daughterboard independently

| Gate | Evidence before choosing a mechanical envelope |
| --- | --- |
| Installed retainer | Actual socket, selected M1-M4 position, card key/orientation, fastener type, support height and card mating plane. Bare pads and markings do not establish an assembled standoff. |
| Static envelope | Exact card drawing, top and bottom component protrusions, under-card parts and unused retainer positions, case revision and local internal obstructions. |
| Assembly/service motion | Insertion/removal path and retaining-screw access before lid closure; optical connector approach, fiber exit/strain relief and bend specification for the selected parts. |
| Electrical service | Supported endpoint, clock/reset and local supply, actual peak/idle power, driver and measured matched useful delivery; preserve separate boot and management path. |

For an illustrative 22 mm wide rectangular allocation centered on
x=147.5 mm, its right edge is x=158.5 mm. If an invented optical
connector overhangs that edge by another 2 mm, the allocation reaches
x=160.5 mm: 0.5 mm outside the nominal carrier outline. This does not
establish a collision with a real case. It shows why a selected
connector and its approach/swept volume cannot be treated as part of
a card-width designation. There may be legitimate overhang if the
actual enclosing geometry and access allow it; do not infer either
fit or obstruction from the bare plate.

The separate [vertical-clearance guide](CM5-VERTICAL-CLEARANCE.md)
can evaluate a measured local overlapping section once conservative
height bounds and a required gap exist. Static card and lid clearance
still do not certify insertion/removal or fiber bend clearance.
Keep the [mechanical fit record](OMA-CM5-R2-FIT-RECORD.pdf) scoped
to the four stock carrier case posts. Do not add these M.2 holes to
the original printable fit plate or treat this source review as
a manufacturing drawing.
