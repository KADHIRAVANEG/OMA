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
   A round plug test is not an upper bound on lateral clearance in a
   noncircular printed hole; see the separate form check below.
3. Record values in integer micrometres. Round an upper diameter up, a lower
   diameter down, and increase the center error bound to cover coordinate
   rounding. If the bounds are unknown, record the fit as unverified rather
   than entering zero. If no obstruction appears, try a small gauge on the
   actual chassis without forcing fasteners, then verify all intended mounts
   together and inspect connectors, cable approach and component clearance.

The [blank A4 four-post fit record](OMA-CM5-R2-FIT-RECORD.pdf) is intended
for an actual supervised unpowered inspection, not a geometry template.
It records the four stock case IDs, actual hole and shaft limits,
separate frame and measurement uncertainty, individual passage and
the separate simultaneous-fit and seating observations. Never treat a
blank numeric cell as zero. Retain evidence references for the recorded bounds.
To rebuild the record (ReportLab 4.4.10 used for the checked output):

```sh
PYTHONPATH=src python cad/cm5-fit/build_fit_record.py docs/mechanical/OMA-CM5-R2-FIT-RECORD.pdf
pytest -q tests/test_cm5_fit_record.py
```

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

## A passing round plug is not a hole-form measurement

Keep individual through-hole passage and optimistic lateral clearance separate.
A largest passing round plug does not bound the outer cross section of an oval
or otherwise irregular printed hole. One or two caliper spans or a top-face
photo also cannot establish the full opening through the print thickness.
For the circular rejection screen, a defensible outer circular enclosure and
its center uncertainty can be used conservatively, if actually established.
Otherwise withhold the numerical physical verdict; do not substitute nominal
CAD or the largest passing plug for an upper diameter.

Synthetic counterexample in millimetres (not an OMA print): two straight oval
holes have 3.20 x 2.60 sections, 58.00 center pitch and major axes along the
pitch. The largest round plug is 2.60; two 2.50 pins on a 58.30 pitch can fit
at opposite 0.15 offsets along the major axis. Using the plug as the circular
hole upper bound would incorrectly reject: two radial clearances of 0.05
cannot absorb the 0.30 mismatch. In the ideal elliptical control, the maximum
of the normalized ellipse function on each pin boundary is 0.9504183 at
0.15 offset (inside) and 1.0280045 at 0.30 offset (outside). The genuinely
circular 2.60 mm case does reject. A verified circular outer enclosure of
3.20 mm about each ellipse center would instead withhold rejection. An
enclosure check is still necessary-only.

Reproduce the exact rational ellipse-boundary control and the circular
screen comparison with `pytest -q tests/test_mount_hole_form.py`.
For a later physical operator check, record the actual through-shaft,
individual unforced passage, profile/form and center uncertainty separately,
then observe all four fixed posts together without force and check seating.
[Moylan et al., NIST (2014), sections 8.1.2-8.1.3 and 8.2](https://nvlpubs.nist.gov/nistpubs/jres/119/jres.119.017.pdf#page=17)
separates hole form, straightness, positions, diameters and measurement strategy.
The source supports separate observables, not an OMA tolerance or qualification.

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

## Four-post consistency beyond pairwise pitch

Even an exact pass at every pair need not mean that four posts can all
fit in one rigid placement. A further necessary check uses any partition
of four established correspondences into two positive and two negative
labels. On each measured part form V = A + C - B - D for one partition.
A planar rigid transformation preserves the norm of V and cancels the
translation. The difference in the two norms cannot exceed the sum
of four optimistic radial clearances plus eight radial center-error
bounds (triangle inequality). Check all three partitions for each
four-label group. The code compares squared doubled norms exactly,
so half-micrometre radial clearances do not need rounding.

Illustrative synthetic coordinates in micrometres are given below
for the nominal labeled stock-post rectangle; these are not measured
chassis posts. Both frames have invented radial center uncertainty
10 micrometres per center, optimistic hole diameter 2700 and pin
diameter 2500.

| Label | Hole center (x,y) | Invented pin center (x,y) |
| --- | --- | --- |
| A | 11000, 8000 | 11095, 8095 |
| B | 132500, 8000 | 132405, 7905 |
| C | 132500, 77000 | 132595, 77095 |
| D | 11000, 77000 | 10905, 76905 |

All six pitch mismatches are at most 191 micrometres, hence every pair
passes even before adding the center uncertainty. But the hole vector
A+C-B-D is zero and the pin vector is (380,380), with norm about
537.401 micrometres. The maximum permitted norm difference is
4 * 100 + 8 * 10 = 480 micrometres. A simultaneous placement is ruled
out under the supplied bounds. This does not imply that a real stock
case fails.

After establishing labels and passing the individual diameter/pitch
screen, use the additional necessary check
`oma.mount_pitch.screen_four_mount_vectors(mounts)` with at least four
distinct `Mount` records. Any returned partition names its positive
and negative labels and which norm exceeds the maximum difference.
Run the reproduced counterexample, strict-clearance equality and
rigid-transform controls with `pytest -q tests/test_mount_four_vector.py`.
No obstruction still does not prove fit: the orientation witness,
actual simultaneous placement and three-dimensional clearances remain
separate. No STL, blueprint or nominal mechanical geometry changed.

## Seating is distinct from an in-plane fit

An unpowered, untightened gauge can clear all four stock case posts and still
rock on their support faces. In a later authorized physical fit observation,
check that the bare gauge seats without force or fastener preload, and record
any visible lift or rocking, actual supporting surfaces, case/board revisions
and measurement uncertainty. Do not use the screws to draw a warped or
obstructed plate into position. Record the seating observation separately from
connector alignment or clearance. The [Raspberry Pi case documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html#case-versions)
also distinguishes the independently identified case revisions: version 1
cannot retain both its stock fan and CM5 Cooler, while version 2 can.

A pointwise rejection screen is possible for a planar rigid underside and
four fixed **exact** parallelogram support sites A-B-C-D, ordered cyclically
in a common horizontal coordinate frame. Rectangular sites are one special
case. Measure each support face's height h in a common vertical datum; enter
a conservative height error for each. Predeclare a maximum permitted
nonnegative vertical gap G. The underside plane p obeys

`pA + pC - pB - pD = 0`.

If p = h + g and 0 <= g <= G for each support, then the absolute alternating
sum of the gaps cannot exceed 2G. Thus a contradiction is certain within
this ideal geometry if

`abs(hA + hC - hB - hD) > 2G + eA + eB + eC + eD`,

where measured heights are in the same units and e are their absolute
measurement error bounds. The strict inequality is necessary; equality
is not a rejection. Common translation of all heights or an affine tilt
at the exact sites cancels. This is a pointwise gap witness, not surface-wide
flatness (see [NIST, Rachakonda et al., Sec. 3.1](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=957648#page=3)
for the different two-plane tolerance-zone concept).

An invented 120 micrometre rise at C with A, B and D at zero and 10
micrometres uncertainty at each site yields a 120 micrometre residual
against a 100 micrometre allowance if G is 30. All XY centers can match
exactly, yet this seating screen rejects. With nominal exact heights,
gaps [0,60,0,60] give a planar underside; the best maximum gap is 60.
A pure tilt with heights [0,40,120,80] instead gives zero residual.
The values are a counterexample only, not a chosen manufacturing tolerance
or a measurement of the case.

Use `oma.mount_pitch.screen_four_support_heights(sites, gap_upper)`
and run `pytest -q tests/test_mount_seating.py` to reproduce these checks.
The supplied XY sites must be exact model positions; do not feed rounded
or approximate physical coordinates as exact. Unknown site geometry,
height uncertainty, gap requirement, flexible or nonflat underside, adjustable
posts and clamping deformation require separate evidence; the screen does
not qualify them. A missing obstruction never confirms seating. No STL,
blueprint, physical printing or fit results changed.
