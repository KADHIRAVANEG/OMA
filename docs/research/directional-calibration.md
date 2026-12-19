# Screen the directional power model before fitting it

The [directional-mix study](directional-mix.md) assumes that the electrical
costs of serving the two directions add. A candidate Gigabit pilot can
challenge that assumption within **one** physical setup. This screen does
not compare media, supply 32 Gb/s coefficients, or validate hardware.

## Freeze the experiment

Define the direction labels, traffic profile, received *unique useful*
payload definition, meter boundary, fixed averaging duration, active
directional rates, independent interior workload and practical residual
margin before opening the power captures. Use the same bound equipment,
meter range and sync/reference plane, packet size and pacing profile, and
keep both directions provisioned at idle. Document background/control
traffic separately. Freeze what constitutes complete time, service and
power evidence. The sample completeness flag summarizes that external
evidence; the replay does not establish it. Save the dated plan separately
before collecting samples. The replay digest identifies the input bytes
but cannot prove when the plan was written.

| State | A→B delivered rate | B→A delivered rate | Role |
| --- | ---: | ---: | --- |
| Provisioned idle | 0 | 0 | Baseline power |
| Forward only | A | 0 | Forward increment against idle |
| Reverse only | 0 | B | Reverse increment against idle |
| Duplex | A | B | Test combined effects at the calibration corner |
| Held-out duplex | aA | bB | Check interpolation, with 0 < a, b < 1 |

Keep all five accepted windows disjoint on the same time axis, with
different capture identities. Exact useful rates are derived from integer
payload bits and elapsed microseconds. As designed, a mismatch is a
no-result, not an invitation to round or normalize watts by throughput.
This strict gate is appropriate for a scheduled fixed-bit-count synthetic
exercise. Whether real traces can pass depends on the pilot. A wider
service-matching tolerance would require a separately justified bound on
how power changes with rate.

## Compute two different residuals

1. At the corner, compute `P11 − P10 − P01 + P00`.
2. Predict the held-out point using only `(1−a−b) P00 + a P10 + b P01`;
   report observed minus predicted. The shared idle term is counted once.
   Its weight can be negative, so sign-aware bounds are required.

Both are bounded linear contrasts on a rectangle of watt inputs, not
confidence intervals. A bound wholly inside the predeclared ±margin is
within margin at that point; a disjoint bound is outside margin; all other
cases are inconclusive. Touching the margin on the outside is inconclusive.
Neither residual identifies a mechanism, and a small corner residual is
not proof of additivity, even inside the rectangle. For model acceptance
a held-out miss must remain visible; do not use that point to fit and
then report it as validation.

The input flags, common setup IDs and nonoverlap do not correct meter
alignment, heating or elapsed-time drift. For hardware, retain the
[capture binding](pilot-capture-binding.md),
[meter windows](pilot-meter-coverage.md) and
[timing evidence](pilot-timing.md) separately. Predeclare independently
repeated order-balanced blocks, including adequate settling, and examine
state mean timing and carryover before attributing residuals to duplex
interaction; a single four-state sequence cannot make that distinction.
Apply the screen separately for each medium. Do not pool these residuals
across meter boundaries or transfer them to higher-speed links.

## Replay the counterexample

```sh
python -m oma.directional_calibration_io docs/research/fixtures/directional-calibration-synthetic.json
```

The invented ±50 mW margin and endpoint power intervals give a corner
residual of −40 to +40 mW. The independently supplied 150/100 Mb/s
interior point gives +180 to +220 mW against the same additive model.
Thus the corner alone would miss the deviation. These are exact arithmetic
checks on invented values, not measurements or an uncertainty budget.
