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
