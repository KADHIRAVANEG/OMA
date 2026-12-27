# CM5 carrier vertical-clearance evidence

The printable OMA gauge models only the bare CM5IO board envelope. Passing
the gauge through a chassis or aligning its holes cannot qualify the
installed module, connector, cable, cooler or fan. Keep the vertical stack
and planar fit gates separate.

## Source and revision identity

The [CM5 current datasheet, RP-008180-DS-9, section 4.1.1](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-9-cm5-datasheet.pdf#page=17)
provides two connector options. Use the carrier's top surface as the
nominal datum; all figures below are millimetres, not tolerance limits.

| Carrier receptacle | Nominal module PCB stack | Nominal underside component space | Nominal mounted module height |
| --- | ---: | ---: | ---: |
| Amphenol 10164227-1001A1RLF | 1.50 | 0 | 4.94 |
| Amphenol 10164227-1004A1RLF | 4.00 | 2.50 | 7.44 |

The 4.94 and 7.44 nominal heights are consistent with the corresponding
stack plus the 1.24 nominal PCB thickness and the 2.20 nominal SoC
height. The specification separately gives PCB thickness tolerance of
10% and SoC height tolerance of 0.15 mm. These do not by themselves
specify the assembled connector, board warp, or complete accessory
envelope. Do not treat the nominal heights as upper limits.

The [CM5IO revision 2 design archive](https://pip.raspberrypi.com/categories/1098-design-files)
was retrieved 27 December 2026; its SHA-256 equals the reference
already recorded for the OMA fit gauge:

`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`

In its CM5IO.kicad_pcb, the Module1 footprint records the short
Amphenol connector suffix in Field5 and Field6 and loads two matching
short-connector solid model instances. The BOM text groups Module1
rather than separately identifying the sockets. Thus the reference CAD
configuration uses the short stack; this is evidence of design intent,
not the component installed in an actual board or a measurement. Check
the actual hardware revision, component suffix and support height before
using either option. No vendor design files or models are redistributed.

The [case PCN 29](https://pip-assets.raspberrypi.com/categories/1266-pcn/documents/RP-008905-PC-2-PCN%2029_%20Compute%20Module%205%20IO%20Board%20Case%20Revision%202.pdf#page=4)
identifies moved fan and vent positions in case revision 2.
The [official case documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html#case-versions)
distinguishes the original case, where the fan must be removed to
accommodate a CM5 Cooler, from the updated case accommodating both.
The matching external size is not evidence of matching internal clearance.
Case revision and IO board revision are independent.

## Coupled clearances

A taller receptacle raises the module by 2.50 mm and nominally recovers
2.50 mm of underneath space at the cost of 2.50 mm of above-module room
at any fixed overlapping lid, fan, or cooler boundary. Moving the entire
carrier relative to the case cannot repair an overlap beneath the module
without changing the relevant relative geometry.

In a constructed local nominal section, let the underside obstruction
require 1.0 mm of module-underneath space and the opposing lid or fan
surface sit at a height of 7.0 mm above the carrier. The short stack
fails the first condition (0 < 1.0); the tall stack fails the second
(7.44 > 7.0). A favorable observation at either surface alone cannot
show that one connector option meets both requirements. A real check
must use the actual component footprints, tolerances and assembly pose,
including cooler, fan and cable swept volumes. These invented
dimensions are not measurements of the Raspberry Pi case or OMA.

For a local vertical section where the two objects overlap in XY,
declare the required nonnegative gap G, the upper surface of the
installed assembly as a conservative interval [Alo,Ahi], and the
opposing lower surface as [Blo,Bhi], all measured in the same vertical
frame. If Bhi - Alo < G, the supplied bounds cannot meet the gap.
If Blo - Ahi >= G, that particular measured section clears under
the bounds. Otherwise withhold the verdict; the intervals alone
do not establish clearance. Do not transfer a result across footprints,
positions or accessories. Equality on the lower bound is supported
only for the explicitly declared gap requirement, not proof of assembly
access or freedom from motion or thermal interference.

Implement the exact local interval arithmetic with
`oma.mount_pitch.screen_local_vertical_gap`; inputs use integer
micrometres with conservative outward rounding. The result carries the
lower and upper gap, along with a scoped obstruction, clearance within
bounds, or unresolved verdict. Run
`pytest -q tests/test_vertical_gap.py` for the nominal contradiction,
common-datum shift, equality and exhaustive 1,125 small-integer
interval/requirement combinations. These checks verify arithmetic,
not physical dimensions or fit.

## Future unpowered inspection record

| Gate | Retain before interpreting |
| --- | --- |
| Carrier to case | Identified case and PCB revisions, bare-board size, support heights, underside component protrusions, case bottom/reference planes, mounting-screw and cable access. |
| Module to carrier | Both installed socket suffixes, actual seating and support heights, component outlines under the module and any applicable gap, with offsets and uncertainty. |
| Module to case | Local ceiling and lid obstruction map, fitted cooler and fan positions, clip, screw and cable motion; vertical gap lower and upper bounds in the same datum. |
| Functional qualification | Independent thermal operating conditions, safe power design, optical and electrical link evidence. A geometric screen is not a pass for these gates. |

Record the actual assembly configuration and fail or withhold each
gate independently. The existing STL and dimensioned flat blueprint
are unchanged. No printer, hardware inspection, purchase, thermal
test, or physical validation was performed.
