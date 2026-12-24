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

## When can a shared calibration error cancel?

The default rectangular envelope deliberately allows each leg's energy
error to take its own extreme. Using one meter for both legs does not
establish that those errors are identical. [NIST TN 1297 Appendix A](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty)
includes covariance in its standard-uncertainty propagation; a shared-error
model can matter, but it must be supported by the actual measurement
process. The following is an exact bounded sensitivity example, **not**
a NIST confidence interval or a calibration of the candidate pilot meter.

Let M be the meter's reported mean active power, G the delivered useful
bit rate, and suppose that in both accepted windows

```text
M_i = a P_i + b + e_i
a > 0, P_i > 0
q = G_optical / G_copper
J/bit ratio (optical/copper) = (M_optical - b - e_optical) /
                              (q (M_copper - b - e_copper))
```

Here a is a genuinely shared positive gain, b a shared additive power
offset, and e_i a residual specific to each leg. This construction assumes
integrated energy divided by elapsed time gives the reported mean over
the same traffic window, and exactly known delivered rates for this
illustration. A shared a cancels from the ratio and its strict ranking,
but not from an absolute joules-per-bit difference. A shared b cancels
from the direction only at equal delivered rates; it can still change the
relative savings. At unequal rates the sign of the difference is the sign of
M_optical − q M_copper − (1−q)b − e_optical + q e_copper.
Do not apply this relation before both directions pass service qualification.

| Invented case | Result under the stated model |
| --- | --- |
| Equal service; M_copper=8 W, M_optical=7.95 W; gains independently in [0.99,1.01], no offset/residual | The possible ratio crosses 1; unresolved. |
| Same numbers, one shared gain, no offset/residual | Ratio exactly 0.99375; optical lower, conditional on shared gain. |
| Same shared gain, residuals independently within ±0.03 W | Possible ratio spans 1; the shared gain alone does not establish a ranking. |
| Equal service; 8 W versus 7.2 W; shared offset within ±0.04 W, no residual | Strict optical advantage, but a 10% relative saving remains unresolved. |
| q=0.99, 8 W versus 7.9205 W; shared offset within ±0.10 W, no residual | The ratio crosses 1 despite the nominal rate difference being only 1%. |

Recompute the conditional endpoints using standard-library fractions:

```python
from fractions import Fraction as F

c, o = F("8"), F("7.95")
a_lo, a_hi = F(".99"), F("1.01")
independent = (o / c * a_lo / a_hi, o / c * a_hi / a_lo)
assert independent[0] < 1 < independent[1]
assert o / c == F("0.99375")
e = F(".03")
residual = ((o - e) / (c + e), (o + e) / (c - e))
assert residual[0] < 1 < residual[1]

saving = [1 - (F("7.2") - b) / (c - b) for b in (F("-.04"), F(".04"))]
assert min(saving) < F(".1") < max(saving)
unequal = [(F("7.9205") - b) / (F(".99") * (c - b)) for b in (F("-.10"), F(".10"))]
assert min(unequal) < 1 < max(unequal)
```

Before considering any joint bound, retain the actual range history,
load and power-factor domain, calibration evidence at the tested operating
points, zero/offset checks, integration behavior, common time alignment,
and drift/reconnect observations. Same serial number, same range, and a
single agreement at one operating point do not independently establish a
shared gain and offset across two measurements. A change of range, load
shape, temperature or line power factor can introduce non-shared terms.
Keep bounded residuals, not just the favorable shared component. Until
the joint model and its bounds are independently justified, retain the
existing wider rectangular verdict; no alternate ranking is inferred from
a meter's nominal accuracy or this sensitivity calculation.
