# Verify continuous evidence for pilot energy

Meter readings can be missing inside a correctly aligned traffic window.
[Yokogawa's WTViewerFreePlus documentation](https://tmi.yokogawa.com/solutions/products/power-analyzers/power-measurement-application-software/wtviewerfreeplus-for-wt300-series-included/)
notes that host software may not collect every update when an instrument
updates faster than the host can read. This does not by itself prove gaps in
any file or interruption of an independent internal accumulator.

- For **integrated bins**, record each interval and integrated energy bounds
  with known units and electrical boundary. Point power polls are not bins.
  Do not interpolate gaps, count overlapping intervals twice, or prorate a
  partly overlapping integral. Select complete bins or obtain justified support.
  A gap requires independently defensible nonnegative power bounds for that
  interval; without it, withhold the whole-window energy and ranking.
- For an **internal cumulative counter**, check a continuous, valid meter-owned
  integration epoch, correct channel, matched and fresh endpoints and no reset
  or rollover. Missing host polls between two valid endpoints need not mean
  missing integration. Apply stated instrument accuracy, display rounding and
  edge-alignment separately. At a 0.01 Wh display increment over 600 seconds
  per medium, display rounding alone can shift the paired watts by 0.12 W.
- Apply the [matched service gate](paired-link-measurements.md) independently.
  Coverage is not evidence that delivered bits, errors or link state match.

## Reproduce the interior-gap witness

Run separately for copper and fiber. The argument below is a **fictional**
power envelope used only to test the calculation:

```sh
for medium in copper fiber; do
  PYTHONPATH=src python -m oma.meter_coverage_io \
    "docs/research/fixtures/pilot-meter-${medium}-synthetic.csv" \
    --start-us 0 --end-us 600000000 --gap-power-uw 0 16000000
done
```

Both windows have a two-second interior gap. Filling it with the recorded
average powers, 8.00 W and 7.98 W, creates an apparent 12 J fiber saving.
Widening with the illustrative envelope gives 4784–4816 J and
4772.04–4804.04 J, respectively. They overlap, so equal delivered bits do not
support a ranking. Without the optional cap the CLI reports unknown total
energy. These are synthetic software fixtures, not hardware measurements.

Use the [cumulative display export screen](pilot-meter-display-export.md) to
normalize two independently witnessed counter readings and plan a resolution
budget without treating it as qualified energy.

Even a meter-owned counter needs a separately qualified
[integration provenance record](pilot-meter-integration-provenance.md).

## Shared reading identities across accepted windows

A continuous cumulative counter may supply exactly the same
raw reading as the end of one accepted interval and the start
of the next. Those are one bounded physical quantity, not two
independent rounding errors. This is useful only when the
actual counter identity, scope, epoch, clock and continuity
are witnessed. Adjacent planned windows are not evidence
that a common reading exists; a settling gap or two independent
host polls must not be silently collapsed.

For the difference of equal-weight mean window watts, assign
each accepted window signed weight +1/n_fiber or -1/n_copper.
Divide its weight by its duration in microseconds, then
multiply by the difference of cumulative microjoule readings.
Collect the resulting coefficients of each *identical raw
reading ID* before applying its closed bounds. A positive
coefficient multiplies lower/upper endpoints in order; a
negative coefficient reverses them. Distinct readings retain
independent rectangular intervals. This enclosure needs no
assumed statistical distribution or covariance; it is not a
confidence interval or an assertion that calibration cancels.

For an invented contiguous eight-window CFFC/FCCF sequence,
each window is 600 seconds and every endpoint is a nearest
rounded 0.01 Wh display (18 J half-step uncertainty).
For the contrast, the nine shared endpoints have signed
coefficient numerators

    +1, -2, 0, +2, -2, +2, 0, -2, +1

over the common denominator 4*600 seconds.
Summing absolute coefficients gives 12. The resulting
rounding-only contrast envelope is +/-0.09 W, compared with
+/-0.12 W when all endpoint appearances are treated as separate
variables. An independent enumeration of all 512 endpoint
corners reproduces the bound with monotonic synthetic readings.
The common endpoint between opposing media has twice the
coefficient magnitude, not zero. Only identical reading
terms of opposite algebraic sign cancel, for example two
adjacent same-medium windows of equal duration and weight.
If the lengths or weights differ, recompute the coefficients.

The new helper `oma.meter_counter_contrast` validates disjoint
accepted windows and identical electrical scope, cumulative
channel and integration epoch, rejects conflicting reading
identity or ambiguous timestamps, and rejects endpoint intervals
with no feasible nondecreasing counter sequence. The final
rectangular interval is conservative even with the monotonic
constraint; it does not claim the tight monotone optimum.
Distinct epochs, unobserved resets, missing counter continuity,
unknown service/coverage or calibration require the existing
separate evidence gates. It is not a pooled E/B comparison.
Do not use this illustrative rounding budget as a specification
of the available meter or a requirement to eliminate settling
time between actual media changes.

```sh
pytest -q tests/test_meter_counter_contrast.py
```
