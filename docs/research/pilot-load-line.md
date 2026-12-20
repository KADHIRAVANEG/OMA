# Optional Gigabit pilot power-versus-load holdout

The first matched-media run still compares qualified copper and fiber at one
delivered rate. It does not require a fitted power curve. This separate check
asks a narrower follow-up question: within **one unchanged path and traffic
profile**, can a single line between two measured loads predict an independent
intermediate reading to a predeclared practical tolerance?

## Design and evidence boundary

1. Freeze the two anchor roles, intermediate capture roster, acquisition
   windows, and tolerance before looking at results. A linked-idle anchor
   may use zero delivered useful bits only when zero is witnessed; missing
   records are not zero. The loaded anchor need not saturate the link.
2. Keep PHY, media, packet shape, directional split, pacing regime, meter
   plane and acquisition clock fixed. If the profile varies with rate by
   design, freeze the schedule family and distinguish a change of that family
   from the load sweep. Record directional service separately. Aggregate
   delivered payload rate is a valid one-dimensional axis only along that
   fixed directional profile. Do not substitute offered rate or PHY line rate.
3. Each row carries a distinct capture ID, a nonoverlapping half-open
   window, and bounds for delivered useful bit/s and mean microwatts from
   that same prequalified interval. `qualified` is a caller-supplied evidence
   state, not a proof of service, meter alignment, or configuration. Validate
   these upstream. Nonoverlap is not statistical independence; balance or
   check time/order effects rather than assigning all drift to curvature.
4. Require the full interior rate interval to lie strictly inside the
   anchors for all admitted values. For exact rates, the predicted result
   is `(1-w)*P_low + w*P_high`, where `w=(R_mid-R_low)/(R_high-R_low)`.
   Bound that weight by monotonicity in each of the three rate inputs and
   use both extremes when bounding the convex sum; decreasing measured
   power is not silently clipped. Compute observed minus predicted over
   the closed rectangular evidence bounds. These are not confidence
   intervals and do not require a covariance or distribution model.
5. Residual wholly inside the tolerance is compatible for that holdout
   only; wholly beyond one side is inconsistent; partial overlap is
   unresolved. Missing and unqualified observations remain named in the
   roster. Do not average away a miss or tune the line against that holdout.
   A miss does not identify its cause. Reused anchors induce dependence
   across holdout results, which are not independent votes.

## Replay (invented arithmetic only)

```sh
PYTHONPATH=src python -m oma.pilot_load_io docs/research/pilot-load-line-synthetic.json
```

The fixed 25 mW screen finds a miss at the first intermediate reading despite
a compatible second reading; a planned missing record stays unqualified. Exact
rational numbers are JSON pairs of numerator and denominator. This does not
validate a power curve elsewhere, compare two media, estimate bit errors, or
calibrate the 32 Gb/s study. It does not run instruments or accept files
labeled measured. The separate directional calibration check asks about
non-additive directional interaction, not this same-profile two-anchor line.
