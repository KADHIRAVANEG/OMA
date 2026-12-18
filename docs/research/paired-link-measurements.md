# Paired copper/fiber measurement analysis

The matched-link simulator tests assumptions. A bench comparison needs a
separate, equivalent service test and a power boundary covering both endpoints.
The helper in `oma.paired_link` screens **supplied observation bounds**; it does
not run hardware, estimate PHY bit errors, or infer a 32 Gb/s result.

## Before comparing

1. Record link type and rate, packet size, fixed traffic direction and offered
   load, receiver settings, and the pass criterion for the same useful service.
   Use unique delivered application payload bits, not line bits or sent packets.
   Check the first and last sequence ranges, duplicates and receiver drops.
   A quiet receive counter does not establish PHY error rate.
2. Measure loaded energy across both endpoints and any conversion hardware
   inside the declared boundary. Keep the window aligned with counted traffic;
   state meter range, sampling and timing uncertainty. Do not subtract an
   unmeasured overhead or treat idle-subtracted energy as total loaded energy.
3. Compare directional rates separately. Predeclare a minimum rate for each
   direction and a tolerance. The helper accepts a rate pair only if the lower
   bound for each medium is at least the configured fraction of the other
   medium's upper bound, and both lower bounds meet the minimum. Equal sums
   across both directions do not qualify when the direction-level rates differ.
4. Retain runs separately. Repeat under a balanced order and check state/drift
   before pooling. An unknown timebase, shared load or service result should
   disqualify a run instead of being filled in with an estimate.

## Interpret the output

Use `Observation` with elapsed microseconds and integer bounds on delivered
payload bits in each direction. Set `service_qualified` only after the
independent service and window checks. Pass `IntegerBounds` on integrated
loaded microjoules for each trial to `compare`. Treat elapsed time as the
verified traffic-window duration. When an independently justified elapsed-time
interval is available, pass it as `elapsed_bounds_us`. Use the longest duration
for the lower rate and the shortest for the upper rate. The interval must
contain the nominal duration. If the timebase cannot be bounded, withhold service.
Duration uncertainty is separate from meter-to-traffic alignment and does not
change the ratio of integrated energy to delivered bits.

For positive delivered-bit and loaded-energy bounds, the conservative ratio
uses low energy over high bits and high energy over low bits. Values are
expressed as exact rational picojoules per delivered bit. Strictly separated
intervals yield a ranking; touching or overlapping intervals are unresolved.
If service or rate does not qualify, no energy ranking or ratio is returned.
The ranges are not statistical confidence intervals; any additional uncertainty
or correlation needs a documented treatment before drawing a stronger claim.

From the repository root with development tools installed, replay the synthetic
cases with `pytest -q tests/test_paired_link.py`. These verify unequal window
durations, directional rate mismatch, uncertainty, and touching energy bounds;
none are hardware data.
