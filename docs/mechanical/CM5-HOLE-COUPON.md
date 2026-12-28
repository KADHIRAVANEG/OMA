# CM5 print-only clearance coupon

**Status: nominal printable geometry, verified as a digital mesh only. No
printer, physical coupon or chassis fit measurement is available.**

The 44 x 12 x 1.6 mm strip tests individual through-hole passage before
committing to the full 160 x 90 mm bare-board gauge. Its rectangular
bounding footprint is 528 mm2, about 3.7% of the full gauge's 14,400 mm2
bounding footprint; this is not a material, print-time or cost estimate.
The plate thickness and 48-segment hole representation match the nominal
full gauge. The larger holes are illustrative clearance trials, not a
revised OMA board dimension or manufacturing tolerance.

## Files and dimensions

- [Printable STL](../../cad/cm5-fit/oma-cm5-hole-coupon.stl), millimetres.
- [Blender generator](../../cad/cm5-fit/build_hole_coupon.py), creates the
  editable Blender file and STL. Tested with Blender 4.3.2.
- [Full gauge and orientation](../../cad/cm5-fit/README.md), unchanged.

Place the strip in the intended flat print orientation. The short end
margin is 6 mm (first center), and the opposite end margin is 8 mm.
Read from the 6 mm end. The y coordinate of every center is 6 mm.

| Hole | X center (mm) | Nominal cutter (mm) | Ideal mesh across flats (mm) |
| --- | ---: | ---: | ---: |
| 1 | 6 | 2.70 | 2.69422 |
| 2 | 16 | 2.80 | 2.79400 |
| 3 | 26 | 2.90 | 2.89379 |
| 4 | 36 | 3.00 | 2.99358 |

An inscribed regular 48-gon gives across-flats diameter
`D * cos(pi / 48)`; these are geometry, not measured plastic sizes.
The binary mesh is a single closed orientable surface with four
through-openings (Euler characteristic -6). Opposed edge winding alone
cannot distinguish a globally inverted shell: the signed volume from
triangle vertices also has to be positive and consistent with the
rectangular area less four regular 48-gons, times nominal thickness.
The committed mesh gives 804.025712 mm3 versus the independent nominal
804.025706 mm3 (geometric volume, not predicted print material).
The bounds, both face openings and an inverted-shell rejection are
independently inspected by `tests/test_cm5_hole_coupon.py`.

Regenerate from the repository root:

```sh
blender -b -P cad/cm5-fit/build_hole_coupon.py -- /tmp/oma-cm5-coupon
pytest -q tests/test_cm5_hole_coupon.py
```

## First physical operator record (blank until a supervised print)

Use the same intended filament, nozzle, layer height, first-layer
settings, orientation and slicer profile as the full plate. Import at
100% in millimetres. Record printer/profile revision, material, nozzle,
layer and first-layer settings, cooldown, case/shaft identity and
measuring instrument with uncertainty. Record whether postprocessing
occurred; do not ream the holes with a screw. Use the actual passing
shaft dimension, not just an M2.5 thread designation.

After cooldown, test each hole from both faces without forcing or
turning the shaft. Record slip-through, blocked, or not checked; if
one face is blocked, investigate the first-layer lip, not a presumed
bulk diameter. [Prusa's first-layer explanation](https://help.prusa3d.com/article/elephant-foot-compensation_114487)
describes the mechanism; the actual print and material are untested.

| Hole | From build face | From upper face | Shape / measurement evidence ID |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |

Passage is not an upper bound on lateral clearance, hole form or center
position; see the [mounting-pitch guide](CM5-MOUNT-PITCH-SCREEN.md#a-passing-round-plug-is-not-a-hole-form-measurement).
Do not infer print scale from the hole sequence or resize the canonical
STL. If a local print-only variant is necessary, retain the full
nominal gauge and name the variant separately. The strip does not
test the 121.5 x 69 mm case-mount pitch, large-area distortion, warp,
seating, connectors or cooling. Only a later actual four-post
unforced fit and independent enclosure checks can address those gates.
No print, lab access, manufacture or physical fit is claimed.
