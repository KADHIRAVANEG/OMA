# CM5IO Rev 2 nominal mechanical fit

## What to open

| Artifact | Intended use |
| --- | --- |
| [Full-scale print blueprint](OMA-CM5-R2-PRINT-BLUEPRINT.pdf) | Flat 1:1 outline and hole drawing; dimensions and hole identities |
| [Orientation card](OMA-CM5-R2-ORIENTATION-CARD.pdf) | Establish the top face, connector edge and asymmetric orientation |
| [Small clearance coupon](CM5-HOLE-COUPON.md) | Evaluate nominal through-hole clearance before the full gauge |
| [Full fit-plate STL](../../cad/cm5-fit/oma-cm5io-r2-fit.stl) | Nominal 160 x 90 x 1.6 mm flat board envelope |
| [Blank four-post fit record](OMA-CM5-R2-FIT-RECORD.pdf) | Record measured centers, bounds and separate seating observations |
| [CAD source and evidence](../../cad/cm5-fit/README.md) | Blender regeneration commands, reference provenance and geometric checks |

Start with a paper check when a printer and chassis are available.
Print the blueprint page 1 on A4 landscape at Actual size / 100%,
not Fit to page. Measure the 50 mm reference square in both directions
before comparing the outline; do not mirror it or use it as a drill jig.
Page 2 distinguishes stock case posts 3, 4, 7 and 8 (121.5 x 69 mm
pitch) from accessory mounting holes 1, 2, 5 and 6 (58 x 49 mm pitch).
Use page 2 only to identify the corresponding centers on the full-scale
page 1; do not measure the reduced reference drawing. Confirm that the
whole outline, scale square and four stock-post circles are visible.
[Adobe's print guidance](https://helpx.adobe.com/acrobat/desktop/print-documents/set-up-and-print-pdfs/page-size.html)
notes that unscaled output can still crop content.

The two 50 mm lengths check axis scale but cannot exclude skew. Where
the measuring tool and printed center locations permit, record both
opposite-center spans 3-8 and 4-7 on page 1. Each nominal span is
139.726 mm (sqrt(121.5^2 + 69^2)); also retain the scale-square readings.
Record a credible absolute error bound for each diagonal, including
center-location and readout uncertainty. If the absolute measured
difference exceeds the sum of those bounds, equal diagonals are excluded.
If it does not, skew remains unresolved; this is not a print-acceptance
tolerance or a certificate that the paper is square. Equal diagonals
also cannot detect a mirror or every local distortion.

For illustration only, a uniform affine skew of 0.1 degree preserves
both 50 mm side lengths and the two mounting pitches, while the
nominal diagonals become 139.830 and 139.621 mm (difference 0.209 mm).
With an absolute bound of 0.15 mm on each diagonal, that difference
is unresolved; with bounds of 0.05 mm each it excludes equality.
This is a mathematical counterexample, not a printer measurement.
Reproduce it with the stock coordinate roster via
`pytest -q tests/test_cm5_blueprint_vector.py -k paper_skew`.

Use the orientation card and [mounting-pitch screen](CM5-MOUNT-PITCH-SCREEN.md)
before a later unpowered fit check.

For a future physical print, import the STL in millimetres at 100%.
Use the coupon first where appropriate and measure the finished holes.
Do not scale the entire gauge to compensate for hole shrinkage or
record nominal values as measurements. Keep hole passage, actual
hole-form bounds and all-post seating observations separate.

The gauge and blueprint cannot establish physical fit, port access,
cable space, cooler clearance or electrical compatibility. See the
[vertical clearance](CM5-VERTICAL-CLEARANCE.md),
[USB-C mating](CM5-USB-C-MATING.md) and
[M.2 retention](CM5-M2-RETENTION.md) evidence before an installed-system
review. No physical print, chassis fit, functioning motherboard or PCB
fabrication is qualified by these artifacts.

## Digital scale readback

The current two-page blueprint's page tree and decoded page-one vector
stream are checked independently of its printed labels. The media box
is 297 x 210 mm; the unscaled outline spans 160 x 90 mm, with 3.5 mm
corner tangent offsets. All eight 2.7 mm circular path bounds are
compared with the nominal hole-center coordinates, and the separate
reference square has 50 mm sides. The test checks the vector centerline
geometry within 0.001 mm of the nominal values, not printer tolerances.
Three intentional decoded-stream mutations (a nonidentity graphics
transform, a distorted scale square and a displaced hole-path point)
must be rejected. Run `pytest -q tests/test_cm5_blueprint_vector.py`.
The PDF bytes remain unchanged, and no physical printed result is claimed.

The digital check also follows the catalog-selected page tree and both
leaf-parent references, rejects inherited or leaf crop boxes
([ISO 32000-1, Table 30](https://opensource.adobe.com/dc-acrobat-sdk-docs/standards/pdfstandards/pdf/PDF32000_2008.pdf#page=85)), and rejects
unsupported clipping-path or external graphics-state operators. A valid
disposable PDF with a 300-point parent-only crop has an effective width
of 105.833 mm despite retaining the original 297 mm MediaBox and 160 mm
outline; Poppler and pypdf independently report the narrower viewport.
The previous coordinate-only verifier accepted analogous dictionary and
clipping-path mutations. The committed PDF is unchanged. These are digital
viewport checks, not a general PDF interpreter or physical print test.
