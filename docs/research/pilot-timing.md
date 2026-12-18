# Check timing before comparing pilot power

This is a protocol for the proposed Gigabit pilot, not data from a board or
switch. First do a same-medium reconnect shakedown and verify matching traffic,
both-end power coverage, meter alignment, and sufficient stabilization. Record
all runs and preserve invalid/rejected runs and their reasons separately.

## Predeclare the comparison

- With fixed service and average **watts** as the outcome, plan two consecutive
  four-window sequences, ABBA then BAAB, and say which medium starts. Use each
  window once with equal weight, retain actual start/end timestamps on one
  clock, allow a predeclared settling interval, and do not substitute the planned
  timestamps. Do not present incomplete blocks as balanced.
- Take the difference in the two media's mean window powers, fiber minus
  copper. A shared additive power drift of b*t + q*t² contributes
  b times the difference of mean time and q times the difference of mean
  squared time. Here t is minutes from a declared origin. The squared moment
  includes window width; just squaring each midpoint misses that contribution.
  [NIST's linear-drift example](https://itl.nist.gov/div898/handbook/mpc/section3/mpc3312.htm)
  is background, not validation of this particular pilot.
- Record justified coefficient bounds about that origin before interpreting
  the result, or mark the modeled bound unknown. These moments do not account
  for media-specific drift, carryover, other drift shapes, or meter uncertainty.
  An eight-window block is not eight independent estimates of the medium effect.
  If timing makes the margin ambiguous, rerun or withhold the ranking rather
  than correcting it after seeing the result.

## Replay the synthetic late-window case

The file contains accepted window bounds in integer microseconds relative to
a common reference. Negative times can represent a window before the declared
origin. The example delays the final midpoint from minute 70 to minute 77.

```sh
PYTHONPATH=src python -m oma.pilot_timing \
  docs/research/fixtures/pilot-timing-late-synthetic.csv --origin-us 0 \
  --first copper --linear-limit 12 --quadratic-limit 0.1
```

Expect a mean-time difference of 7/4 minutes, a squared-time difference of
1029/4 minutes², and an illustrative bias bound of 1869/40 mW (46.725 mW).
An injected −40 mW difference could read +6.725 mW at that adverse corner.
The limits are synthetic stress inputs, not real instrument specifications.
Omit both limits if unknown. A missing window or wrong order is rejected.

Compare loaded energy per delivered bit separately using the service gate in
[paired copper/fiber analysis](paired-link-measurements.md). Watts and
joules per delivered bit are different outcomes if delivered rates differ.
