# Directional Target A payload exposure

This is a **software-only acceptance control** for a future authorized,
coordinated physical trial. It does not qualify either A0 or A1 hardware.
A-06 and A-07 concern two distinct receive directions. Report each
direction from its own receiving endpoint, not from the sum of both
receivers. Keep this low-rate diagnostic separate from the 32 Gb/s
hypothetical matched-link study and the Gigabit pilot.

## Denominator and statistical scope

For a fixed collection of N independently and identically distributed
eligible payload-bit observations with no errors, the conditional
one-sided upper limit is obtained by solving (1-p)^N = alpha:
p = 1 - alpha^(1/N), with alpha = 0.05 for 95% coverage.
See [NIST exact binomial limits](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm).
This is a model-dependent payload mismatch bound, **not a physical BER
measurement**. Framing, start/stop bits, missing bytes/frames, reconstruction,
and burst dependence can invalidate a naive bit-independence assumption.
Do not assert independence merely because the record's error count is zero.

A clean synthetic example with 2,930 complete frames per direction has
1,500,160 compared payload bits each. If pooled, the 3,000,320 bits
would appear to pass the 1e-6 screen (about 9.98e-7).
Separately, both limits are about 2.00e-6, so neither direction passes.
A missing direction cannot qualify the pair. The optional 97.5% limits
allocate alpha=0.025 to each direction; by the union bound, both limits
then have at least 95% simultaneous coverage under the individual
binomial assumptions, without assuming independence between directions.
Two individual 95% limits alone do not guarantee simultaneous 95% coverage.
For machine-readable decisions, the existing `both_initial_screens` and
`both_stretch_screens` retain their marginal interpretation: two individual
95% screens must pass. The new `simultaneous_95_initial_screen` and
`simultaneous_95_stretch_screen` each require both 97.5% upper limits to be
at or below the corresponding target with complete evidence. A missing or
ineligible direction cannot pass either interpretation. This simultaneous
confidence statement is conditional on the binomial model within each
direction, not a new error measurement or an independence assertion between
directions. Even 3,000,320 eligible bits per direction with no errors pass the
marginal initial screens while failing the simultaneous one.

## Predeclare the statistical deliverable

The single decision "both directions meet their specified thresholds" is
not the same as reporting a pair of simultaneously covering upper limits.
Consider the directional hypotheses pAB >= tAB and pBA >= tBA for the
predeclared mismatch-rate thresholds. The fixed-sample global null is that
at least one of these propositions is true. The primary qualification
decision requires both directional tests to reject their respective nulls.
If the global null is true, at least one local null is true, and the event
that both tests reject is a subset of rejecting that true local null. Thus
the false qualification probability is bounded by 0.05 when the local
tests are valid level-0.05 tests. No independence between directions is
needed for this argument. This is the intersection-union principle
([Berger and Hsu, 1996, Statistical Science 11(4), Sec. 3, Theorem 1](https://doi.org/10.1214/ss/1032280304);
[author PDF](https://www.public.asu.edu/~rlberge1/papers/statsci96.pdf#page=6)).

Under the zero-event fixed-window binomial model, the probability at a
local null boundary t of observing zero events in N eligible bits is
(1-t)^N. The existing per-direction and both-direction screens withhold
when any required count or evidence fails, rather than using selective
error-free subwindows. The conjunction result does not give simultaneous
95% coverage of two numerical limits, or permission to report whichever
direction happens to pass. Use the optional 97.5%-per-direction bound
when reporting simultaneous limits. Freeze the intended claim, exposure,
stopping rule and thresholds before collection; do not choose the row
after seeing data or shorten a previously specified run. Neither
statistical statement establishes the physical-bit independence assumption,
actual BER, complete collection or hardware qualification.

## Exposure and wall-clock planning

The existing 74-byte frame carries 64 payload bytes. With 8N1 each
wire byte consumes ten symbols. At the nominal 250 kbaud, a full
frame needs 2.96 ms and the ideal per-direction payload ceiling is
512 / 0.00296 = 172,972.97 bit/s. Use complete frames, not a partial
last payload, to round the exposures upward.

| Screen | Per-direction complete frames | Per-direction payload bits | Ideal minimum serialization time |
|---|---:|---:|---:|
| A-06 initial | 5,860 | 3,000,320 | 17.3456 s |
| One hour continuous (ideal ceiling) | 1,216,216 | 622,702,592 | approximately 1 hour |
| A-07 stretch | 5,851,563 | 2,996,000,256 | 17,320.62648 s (4 h 48 min 40.63 s) |
| Optional simultaneous 95% initial | 7,205 | 3,688,960 | 21.3268 s |
| Optional simultaneous 95% stretch | 7,204,843 | 3,688,879,616 | 21,326.33528 s (5 h 55 min 26.34 s) |

The two simultaneous planning rows use
ceil(log(0.025) / log(1 - target)) bits before frame rounding:
3,688,878 and 3,688,879,453 respectively. The regression checks the
last insufficient complete frame and first sufficient complete frame,
including unequal directional samples. The optional simultaneous stretch
row supersedes the earlier conservative rounded planning example; the
A-06 and A-07 marginal requirements have not changed. The simultaneous
stretch row needs 1,353,280 additional complete frames per direction,
equivalent to 4,005.7088 s (1 h 6 min 45.71 s) of ideal serialization
for concurrently exercised directions. That distinction matters when
planning a future bench slot, but actual runtime remains unmeasured.

The one-hour continuous screen is a distinct reliability observation,
not the stretch test: its ideal sample gives about 4.81e-9 at 95% in
each direction. Real pauses, gaps, rate variation, CPU/diagnostics
and reconciliation extend duration. If both directions run concurrently
the serialization time floor for the pair is not the sum. These are
nominal-rate planning calculations, not timing measurements. The original
scalar values in prototype-budget.json are planning arithmetic for a
single denominator, not evidence of either direction or pair acceptance.

## Offered load is separate from successful delivery

The unchanged [Target A transmitter](../../firmware/src/mega2560.c)
feeds USART1 from the foreground loop, using UDRE1 rather than a
transmit-refill interrupt. The same loop drains received bytes,
generates the next frame and formats and seals diagnostics.
[Microchip DS40002211A, sections 22.6.1 and 22.6.3](https://ww1.microchip.com/downloads/en/devicedoc/atmega640-1280-1281-2560-2561-datasheet-ds40002211a.pdf#page=207)
distinguishes the CPU-facing transmit buffer from the serial shifter.
If foreground service is delayed beyond the available buffered data,
the next UART start bit can be late while all transmitted bytes remain
correct. This is a possible source-side idle interval, not an observed
delay or a demonstrated defect in the current firmware.

Consider three idealized, perfectly received schedules for the
7,205-frame simultaneous initial exposure row in one direction.
Each sends exactly 533,170 UART characters (7,205 * 74) and 3,688,960 useful bits.
All schedules have the same complete-frame counts and zero payload
mismatches. Measure elapsed time from the first start bit to the end
of the final stop bit, with exactly 250,000 symbols/s and no boundary
idle. The two interrupted schedules add equal total idle at different
locations between frames.

| Synthetic schedule | Extra high idle | Elapsed time (s) | Useful bit/s | Largest additional inter-frame idle |
|---|---:|---:|---:|---:|
| Continuous | 0 s | 21.3268 | 172,972.97 | 0 us |
| 100 us at every frame boundary | 0.7204 s | 22.0472 | 167,321.02 | 100 us |
| Same total idle at one boundary | 0.7204 s | 22.0472 | 167,321.02 | 720,400 us |

Both interrupted examples have 3.27% lower useful goodput than the first.
The last two have identical aggregate useful goodput, but different
worst gaps. The arbitrary inserted gaps are not derived from execution
time, hardware, or a prediction of firmware behavior. A long pause may
also alter the meaning of time-dependent diagnostics such as `up`;
the table equates delivery counts, not entire diagnostic logs.

Reproduce the numbers using integer microseconds and exact fractions:

```python
from fractions import Fraction

frames = 7205
chars = frames * 74
bits = frames * 64 * 8
continuous_us = chars * 40
distributed_us = (frames - 1) * 100
concentrated_us = distributed_us
assert (chars, bits, continuous_us) == (533170, 3688960, 21326800)
assert continuous_us + distributed_us == 22047200
for extra in (0, distributed_us, concentrated_us):
    elapsed = Fraction(continuous_us + extra, 1000000)
    print(float(elapsed), float(bits / elapsed))
```

For future physical evidence, predeclare the offered-load target,
gap tolerance, timing resolution, and intended full-duplex overlap
before collection. For each direction, distinguish these observations:

- Complete transmitted frames and matching receiver outcomes, using
  the existing pause/drain and epoch reconciliation.
- Independently timed TX1 character starts and actual symbol period.
  In 8N1, adjacent character starts at continuous transmission are
  ten symbol periods apart. Report additional idle separately within
  an OMA frame and between OMA frames, including the largest resolved
  extra gap, total observed extra idle and the capture interval.
  Do not classify a difference smaller than the timing uncertainty as
  a resolved gap, or derive timebase accuracy from the same MCU clock.
- Actual delivered payload rate over the specified independently
  timed measurement epoch, not the nominal serialization ceiling.
  Identify the common interval during which both directions were
  active. Preserve planned pauses and unplanned gaps separately, and
  report acquisition coverage. A sampled TX1 trace cannot establish
  the absence of gaps elsewhere in a longer epoch.

A clean receiver count can support the count-based conditional
exposure calculation without qualifying sustained offered load.
Separate source-side idle from receiver-side loss when analyzing
a future authorized test. Under the intended A0 logic, high idle
also means the LED drive is off (see [UART interface](../interfaces/prototype-uart.md)),
so a nominal-rate assumption does not establish optical duty cycle
or energy. No electrical trace, timing, duty cycle, energy or
physical reliability has been measured by these controls.

## Optional raw capture consistency gate

Before manually reconciling a candidate measurement epoch, the revised
console checker can audit necessary counter relations in a bounded,
nonwrapping window of one receiver. Use the exact raw LF records, not a
terminal-rendered text copy. For example:

```sh
python -m oma.target_a_console endpoint-a.bin --max-report-gap-ms 1500
```

The gap limit is an operator-selected local-tick policy, not an instrument
accuracy specification. The firmware samples its local `ms`, and creates
a report only after at least 1000 local ticks since the prior attempt.
The additional mode refuses adjacent report attempts with a local
difference outside [1000, configured maximum], a changed receiver epoch,
any decrease in the tracked counters or report wrap, and fewer than two
records. It intentionally refuses wrap instead of guessing the number
of wraps. The operator must independently establish a bounded continuous
session with no counter resets or wraps and the identities of the endpoints.
An entire omitted/restarted capture, coincidental identity aliases or
physical-time continuity cannot be inferred merely from local records.

The counter increments are from the actual receiver update rules in
[oma_protocol.c](../../firmware/src/oma_protocol.c) and diagnostic sampling
in [mega2560.c](../../firmware/src/mega2560.c):

- Each CRC-valid header candidate consumed as a full frame increments
  `frames` once and `bits` by 512 independently of payload validity.
- At every snapshot, including the initial record, the low 41 bits of
  `bits` must equal `512 * frames`. The counters are reset together and
  advance by 512 and 1 respectively; the modulus 512 * 2^32 divides 2^64,
  so older wraps do not invalidate this necessary congruence.
  A constant spurious offset of 1 bit or 512 bits can survive a delta-only
  audit even with valid raw CRCs. The stronger check refuses both; it
  also accepts consistent synthetic prior-wrap histories without inferring
  that any wrap or continuous boot actually occurred.
- The increase of `errors` cannot exceed the increase of `bits`.
- `good`, `reorder` and `crc` are disjoint candidate outcomes within
  the selected nonwrapping interval. Their total cannot exceed the increase
  in `frames`. A payload mismatch that nevertheless has a matching
  payload CRC need not be counted in any of the three categories.
- Let U be the increase in frames minus the increases in good and
  reorder, and C the increase in crc. The actual firmware requires zero
  payload mismatch bits for both qualified sequence outcomes. Each
  remaining CRC-good candidate contributes at least one mismatch bit;
  a CRC-bad candidate may contribute none (only the CRC bytes may differ).
  Consequently the mismatch increment E must satisfy
  U - C <= E <= 512 * U, inclusive, in addition to the disjoint-outcome
  constraint C <= U. This is a necessary counter consistency check,
  not a reconstruction of individual frames or wire errors.
- The firmware increments gaps only when a payload-qualified
  in-order/ahead candidate advances the expected sequence after
  initialization. Its unsigned sequence delta must be below 2^31.
  In a no-wrap measurement interval, gap increments therefore cannot
  exceed (2^31 - 1) times the increase in good. In particular no new
  good frame means no new gap count. The exact half-range delta is
  treated as reordered, not a forward gap. This is a necessary
  consistency bound for the actual parser, not a bound on real losses.
  An offline native harness using the unchanged C parser on CRC-valid
  frames confirmed both edges: reset, feed sequence 0 then 0x80000000
  yields good=2, gaps=2147483647 and reorder=0; reset, feed sequence 0
  then 0x80000001 yields good=1, gaps=0 and reorder=1. These are
  arbitrary generated sequence jumps, not an observed physical loss.
- Gap/header/UART/overrun counts are distinct event indicators. Do not
  add them to a physical bit error numerator. `txseq` is queued-frame
  progress, not proof of physical transmission.

A re-sealed synthetic log can have correct report CRCs and successive
ordinals yet report one extra compared bit without any candidate frame,
or count the same one candidate as both newly good and bad-CRC. The
ordinary byte-integrity check accepts these constructed records; the
measurement-window mode rejects them. A valid control with five new
candidates, 2560 compared bits, two newly good, one reordered, one CRC
failure and one other mismatch is consistent but not error-free.
Additional sealed synthetic controls show the tighter constraint: one
newly good frame cannot account for one mismatch; one candidate with
zero qualified outcomes, zero CRC failures and zero mismatches is
impossible; a CRC failure with zero payload mismatches is permitted.
Two CRC-good unqualified candidates require at least two mismatch bits.
These checks use only within-window increments, preserving the prior-wrap
scope of absolute counter checks.

The mode reports local interval and exact deltas for review, never
automatically declares a service pass, a BER estimate, or calibrated
goodput. Local tick uncertainty, independently witnessed sender
completion, synchronized epoch boundaries, loss/reordering and missing
prefix/suffix evidence remain separate. The [UART clock screen](../interfaces/prototype-uart.md#clock-only-qualification-screen-offline)
explains why local timing is not independent calibration. Use ordinary
byte-integrity mode to inspect records outside the deliberately restricted
no-wrap measurement window.

## Reviewed summary interface

Follow the [firmware epoch workflow](../../firmware/README.md) first.
For A to B bind the transmitter's completed sequence increments to B's
receiver epoch; reverse that mapping for B to A. Only use deltas with
known counter wrap/boot continuity, both peers freshly paused and drained
at boundaries, capture completeness, and reconciliation from independent
TX and RX records. Store raw logs, endpoint identities, chosen run window,
instrument/clock conditions, and review records separately. The JSON
input does not establish those facts or prove they happened.

The summary requires nonnegative counts for completed TX frames,
received candidate frames, good frames, compared bits, mismatch bits,
header/CRC/sequence/reorder/UART/overrun events, diagnostic faults and
reset refusals. Record the firmware revision: after the header-erasure CRC
collision correction, sequence gaps/reordering refer to payload-qualified
candidates only. Missing qualified sequences and CRC/mismatch events can
refer to the same failure; never sum them as a physical error count. It
explicitly records epoch continuity, complete capture,
both peers paused/drained, and sequence reconciliation. The counts must
agree, compared bits must equal good frames times 512, and all event
counts must be zero. Any incomplete/gapped/discontinuous direction
withholds its conditional bound, rather than dropping erasures from
the denominator and presenting a passing bound. The operator must
independently review any counter reset/wrap, missing record or unexpected
end condition; unknown evidence cannot be guessed true.

Replay the synthetic pooled-count trap without equipment:

```sh
python -m oma.target_a_exposure benchmarks/target-a-exposure-pooling-synthetic.json --output /tmp/target-a-exposure-report.json
pytest -q tests/test_target_a_exposure.py
```

The CLI accepts exactly `evidence_kind`, `a_to_b`, and `b_to_a`;
label a control `synthetic_control` and an actual separately reviewed
summary `operator_reviewed_summary`. Use JSON null for an unavailable
direction. Unknown/missing fields, malformed numbers/flags and duplicate
keys are rejected. The label is a declaration, not independent evidence.
The report contains separate conditional bounds, per-direction A-06/A-07
screens, and distinct marginal and simultaneous pair decisions. Even an analytically
passing synthetic screen never sets physical validation true. This helper
does not parse raw UART logs, flash hardware, establish independent-bit
behavior, verify actual energy/timing, or close the optical/electrical
review gates.
