# CM5IO revision 2 USB-C mating datum and case access

The flat OMA carrier fit gauge has no connector shells or cable plug
volumes. A hole alignment pass cannot qualify the access opening or
establish full insertion of the power connector. Treat the populated
reference board, connector family, cable, and case as distinct revisions.

## Audit of the nominal reference

The [official revision 2 design archive](https://pip.raspberrypi.com/categories/1098-design-files)
is pinned by the same SHA-256 as the flat gauge:
`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`.
A fresh inspection of CM5IO.kicad_pcb gives:

| Item | Reference CAD observation |
| --- | --- |
| J11 PCB reference and position | USB-C power and USB 2.0 data, (187,157.525) mm without footprint rotation. |
| Footprint and model | GCT USB4105 family footprint and matching GCT model reference. |
| Component identity fields | Field5 and Field6 contain USBF31-0171; Field7 contains MTCONN. |
| Flattened BOM | J11 uses a GCT-family footprint name but does not resolve a separately identified manufacturer part in the supplier field. |
| Front outline | Straight edge at board Y=160 mm. |
| Nominal CAD front line | Local drawing line at Y=+3.675 mm from the footprint origin. |

The drawing therefore places the front indication at 161.200 mm, or
1.200 mm beyond the nominal board edge. In the gauge's lower-left,
Y-up frame the indication is at Y=-1.200 mm and X=108 mm. This is
an offset of **reference drawing geometry**, not a verified receptacle
mating datum. The fabrication rectangle likewise extends to local
Y=+3.675. The source archive is not a guarantee that the fitted part or
model represents the same shell. The [GCT USB4105 catalog and drawing](https://gct.co/connector/usb4105)
identify a different named family than the populated identity fields.
Do not apply GCT dimensional tolerances to the MTCONN part without the
exact manufacturer drawing or physical evidence. No exact MTCONN
USBF31-0171 drawing was established in this audit.

## Separate full insertion from aperture access

The historical [USB Type-C Release 2.0, section 3.10.3](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019_0.pdf#page=136)
explicitly discusses the relationship of plug overmold and exterior
product surfaces at the fully seated position. Figure 3-80 illustrates
a recommended 0.05 mm minimum local axial clearance. This is cited as
mechanical design precedent, not a current certification claim or an
OMA build tolerance. USB-IF separately lists [Release 2.5](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25);
no compliance assessment of that release is performed here.

Use one axial coordinate pointing outward along the intended insertion
axis. At an overlapping cross section of a specific plug shoulder and
case exterior let the fully seated shoulder position be S, the outer
wall position W, and a predeclared nonnegative required gap G.
Use measured or manufacturer-bounded intervals, not the unqualified CAD
front indication. The gap S-W is bounded by [Slo-Whi, Shi-Wlo].
If the upper limit is less than G, the particular fully seated geometry
cannot meet the stated gap. If the lower limit is at least G, only
that local section clears within the supplied bounds; otherwise withhold.

For a constructed example relative to an arbitrary mating datum,
suppose the fully seated shoulder is between 6.40 and 6.60 mm outward,
the wall is between 6.70 and 6.90 mm outward, and G is 0.05 mm.
Even the optimistic gap is -0.10 mm, so this overlap is a necessary
obstruction although the aperture might admit the metal plug nose.
At a different hypothetical wall location between 6.00 and 6.20 mm,
the worst gap is +0.20 mm for that same shoulder range.
Both examples are invented gauges; neither value defines an actual
CM5IO case, selected cable or connector tolerance. A pocket around the
body changes the overlap assumption, so this local screen does not
automatically reject a recessed but adequately relieved opening.

In a future unpowered assembly examination record separately:

- Actual board and case revision; exact installed connector identity,
  mating datum and bounded nose/shoulder dimensions of the intended cable.
- Aperture at each relevant axial depth, including corner shape,
  wall thickness, chamfer, connector alignment and body/strain-relief sweep.
- Fully seated local shoulder gap and separately the mechanical stop,
  connector alignment and removal/strain-relief clearance. No forceful
  insertion is permitted to overcome geometric obstruction.
- Electrical connection, cable current capability, thermal behavior
  and verification of the intended power supply as separately reviewed gates.

Use the actual overlapping surfaces and common datum, including
measurement and manufacturing bounds. A successful case fit does not
qualify USB Power Delivery or electrical performance. No vendor CAD or
drawings are redistributed, no model geometry changed, and no
hardware fit, electrical test or fabrication is claimed.
