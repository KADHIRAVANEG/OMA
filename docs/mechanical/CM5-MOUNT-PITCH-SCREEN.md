# CM5 fit plate: check mounting pitch before a full print

This is a **rejection screen** for the flat CM5IO Rev 2 fit gauge and a
candidate chassis. It checks whether fixed, circular fasteners can clear
the nominated holes under an optimistic bound. It does not certify a fit,
enclosure clearance, thermal performance or PCB manufacture.

1. Mark corresponding hole and chassis-post IDs with the intended mounting
   face and orientation. Use one flat coordinate frame per part; their
   origins and rotations need not match. Record the gauge and chassis
   revisions, measurement tool, and how the centers and their radial error
   bounds were obtained. A scale square on the paper blueprint checks print
   scaling, not the positions or diameters of a plastic print.
2. Use the round diameter that must actually pass through the plate, not a
   thread designation or the boss's outer diameter. Enter a defensible upper
   bound for each clear hole and a lower bound for each passing shaft. For a
   physical claim, measure the actual parts. CAD values can instead screen
   the nominal design; they do not bound printer error. Do not apply this
   screen unchanged to slots, flexible mounts, floating posts or forced fits.
3. Record values in integer micrometres. Round an upper diameter up, a lower
   diameter down, and increase the center error bound to cover coordinate
   rounding. If the bounds are unknown, record the fit as unverified rather
   than entering zero. If no obstruction appears, try a small gauge on the
   actual chassis without forcing fasteners, then verify all intended mounts
   together and inspect connectors, cable approach and component clearance.

## Synthetic example

For two nominal 2.70 mm holes and 2.50 mm pins, each center can shift at most
0.10 mm within its hole. Two mounts can absorb at most 0.20 mm pitch mismatch
before center uncertainty. A 58.00 mm hole pitch and 58.31 mm pin pitch still
reject if every center is known within 0.025 mm: the four center bounds add
0.10 mm, for a total allowance of 0.30 mm. At exactly 58.30 mm the screen does
not reject. Neither result is an OMA hardware measurement.

```python
from oma.mount_pitch import Center, Mount, screen_mount_pitch

mounts = (
    Mount("A", Center(0, 0, 25), Center(0, 0, 25), 2700, 2500),
    Mount("B", Center(58000, 0, 25), Center(58310, 0, 25), 2700, 2500),
)
assert screen_mount_pitch(mounts)[0].reason == "pin_pitch_larger"
```

The test follows the triangle inequality: a rigid assembly preserves each
part's distances. The difference of a hole-center distance and its paired
pin-center distance cannot exceed the two radial clearances plus the four
center error bounds. The code uses exact integer comparisons, including for
diagonal distances. Passing each necessary pairwise inequality does not
establish one simultaneous assembly position.

## Orientation is a separate gate

Use the [A4 true-size orientation card](OMA-CM5-R2-ORIENTATION-CARD.pdf)
with the existing [two-page blueprint](OMA-CM5-R2-PRINT-BLUEPRINT.pdf).
Keep the STL unchanged. Pin the top face, actual front connector edge
and HDMI-side front-left corner with a removable witness mark before
assigning mount IDs. The stock case posts are legacy paper IDs 3, 4, 7,
8 (vendor H1, H8, H7, H6); the remaining four are accessory/HAT
holes, not additional stock case posts. Label reading direction must
be from the intended component side. Do not flip or mirror the sheet,
and do not accept a rotated unlabelled rectangle as a fit.

The exact stock mount rectangle center is (71.75,42.5) mm. A 180-degree
turn about that point preserves all four unlabelled centers yet moves
the equivalent 160 x 90 mm outline to x=[-16.5,143.5] and y=[-5,85] mm.
A reflection across its vertical centerline also preserves the set.
This is a **synthetic wrong-pose** counterexample, not a claim the
reversed plate seats in a real enclosure. The asymmetric witness
and independently identified connector edge reject these wrong poses.

The pinned vendor reference archive was independently retrieved from
[Raspberry Pi's Rev 2 design files](https://pip.raspberrypi.com/categories/1098-cm5)
and its SHA-256 matched the existing CAD README reference
48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b.
From the KiCad top-view coordinate frame, x=X-79 and y=160-Y in mm:
front is y=0 (J22 then J10 HDMI origins x=23,48; U3 RJ45 x=74,
J12 USB-A x=93, J11 USB-C x=108). The rear is y=90 with SW1
power-button footprint origin x=27.25, y=87.1. The card marks
the orientation, **not** exact connector shells, cut-out or keepout
geometry. The vendor layout is not copied into OMA.

Before a later authorized physical check identify board and case
revisions independently, verify 50 mm paper scale on both axes,
measure actual printed hole diameters through both faces, and observe
all four stock posts simultaneously without force. Separately inspect
front cut-outs, rear button travel, ribbon approach and the unpowered
plug approach/release for the actual connectors retained. The official
[case assembly procedure](https://www.raspberrypi.com/documentation/computers/compute-module.html#case-assembly)
distinguishes front connector positioning, rear button alignment and
ribbon routing. A flat plastic or paper gauge cannot establish these
service clearances, component/lid fit, thermals or electrical operation.

The binary mesh was checked independently: its 89,484 bytes encode
1,788 triangles, the nominal 160 x 90 x 1.6 mm envelope and all
eight bottom-plane openings. The polygonal openings are nominally
2.69421 mm across flats, not a measurement of printed plastic. Do
not revise scale or hole size merely from that polygonal geometry.

To regenerate the supplemental card (ReportLab 4.4.10 used for the
checked output, optional document-build dependency), and to repeat the
binary and wrong-pose controls:

```sh
PYTHONPATH=src python cad/cm5-fit/build_orientation_card.py docs/mechanical/OMA-CM5-R2-ORIENTATION-CARD.pdf
pytest -q tests/test_cm5_orientation.py
```

The card is a non-electrical overlay for reference only. The original
STL and Blender generator are not changed and no physical print or
case-fit evidence exists.
