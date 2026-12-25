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
| Optional simultaneous 95% stretch (conservative 3.689e9 bits per side) | 7,205,079 | 3,689,000,448 | 21,327.03384 s (5 h 55 min 27.03 s) |

The one-hour continuous screen is a distinct reliability observation,
not the stretch test: its ideal sample gives about 4.81e-9 at 95% in
each direction. Real pauses, gaps, rate variation, CPU/diagnostics
and reconciliation extend duration. If both directions run concurrently
the serialization time floor for the pair is not the sum. These are
nominal-rate planning calculations, not timing measurements. The original
scalar values in prototype-budget.json are planning arithmetic for a
single denominator, not evidence of either direction or pair acceptance.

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
screens, and an AND of the direction verdicts. Even an analytically
passing synthetic screen never sets physical validation true. This helper
does not parse raw UART logs, flash hardware, establish independent-bit
behavior, verify actual energy/timing, or close the optical/electrical
review gates.
