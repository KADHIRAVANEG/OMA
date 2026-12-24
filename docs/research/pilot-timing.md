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

## Delivered-rate weighting for mean window energy per useful bit

Time balance in watts is not a drift bound for energy per
delivered bit. If the estimand is the difference between means
of individual window E/B values (equal window weights, not
the pooled sum(E)/sum(B)), each window's shared additive power
term must be divided by that same window's delivered rate.

For a window with duration D microseconds, exact unique
delivered count B, and uniform time moments m1 and m2 in
minutes from the declared origin, define

    k = 1000 D/B
    K0 = mean_fiber(k) - mean_copper(k)
    K1 = mean_fiber(k*m1) - mean_copper(k*m1)
    K2 = mean_fiber(k*m2) - mean_copper(k*m2)

The factor 1000 converts mW*microseconds to picojoules.
If the shared additive power error or drift is
a+b*t+q*t^2 in mW, its contribution to this energy contrast
is exactly a*K0+b*K1+q*K2 in pJ per delivered bit. For
independently justified absolute coefficient limits the
absolute bias is at most A*|K0|+B_limit*|K1|+Q*|K2|.
These are deterministic sensitivity bounds, not confidence
intervals. Coefficient bounds must refer to the declared time
origin, and the underlying drift must be shared and additive.

For an invented eight-window ABBA/BAAB block with two-minute
windows starting at minutes 0,10,...,70, both power timing
moments balance. With 800 Mb/s exact delivered aggregate rate
for copper and 792 Mb/s for fiber, the mean window energy
offset factor is 5/396 pJ/bit per mW. A shared 100 mW offset
alone contributes 125/99 pJ/bit (about 1.263); a hypothetical
-1 pJ/bit contrast could therefore change sign. Even equal
arithmetic mean delivered rates do not cancel the offset
if window rates differ (for example alternating fiber
790/810 Mb/s versus constant copper 800 Mb/s). These are
synthetic arithmetic controls, not rates or errors measured
on the candidate switches.

The separate helper `oma.pilot_energy_drift` accepts
only a complete declared counterbalanced block, exact
positive unique delivered payload counts, and an explicit
independent service qualification for every window.
The qualification flag is not a check of raw traffic.
It requires exact common-clock durations and counts for this
calculation; if these are uncertain, retain the wider
measurement bounds and do not treat nominal counts as exact.
Directional service qualification remains a prerequisite.
Do not use this as a correction to erase meter error,
carryover, service differences, or unobserved drift. It
does not implement pooled E/B or a statistical estimate of
a medium effect. Replay the synthetic independent direct
polynomial integrals with:

```sh
pytest -q tests/test_pilot_energy_drift.py
```
