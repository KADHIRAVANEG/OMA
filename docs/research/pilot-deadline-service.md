# Optional one-way deadline service for the Gigabit pilot

The default pilot compares delivered service and energy, not packet
deadlines. Run this **separate** screen only when a profile requires a
maximum one-way delay. Declare the stream, direction, inclusive deadline,
allowed misses, expected sender sequence range, timestamp plane, reference
clock and receiver guard before reviewing outcomes. Check each required
direction separately. Do not convert a host-timestamp result into wire
latency or use half the round-trip time as a one-way clock correction.

## Evidence needed

- Retain a complete transmitted roster and the verified receipt evidence
  for that same stream. The command takes one retained receipt per
  sequence after integrity checks, with any other copies preserved in
  the raw evidence. A timely valid receipt suffices to establish timely
  delivery. If the retained receipt is already late, a missing earlier
  copy cannot be ruled out without complete observation of the timely
  interval. Duplicate normalized records are refused instead of guessed.
- Bound both timestamps on the declared common reference, including
  clock offset, resolution/skew and timestamping effects. Record the
  available calibration evidence instead of assuming it from units or
  matching labels. The distinctions in
  [RFC 7679 §3.7](https://www.rfc-editor.org/rfc/rfc7679.html#section-3.7)
  motivate this check; host-stamped data does not implement its wire metric.
- Supply a receiver interval only for **guaranteed complete** coverage,
  after uncertainty at the boundaries is accounted for. Missing or late
  receipt evidence can establish a miss only with observation starting
  no later than the earliest possible transmit time and lasting through
  the latest possible transmit time plus deadline and declared guard.
  A gap, dropped log or early stop is not a definite miss. The guard
  changes required observation, not the on-time threshold.

The delay envelope is receive-low minus send-high through receive-high
minus send-low. Its upper endpoint at the deadline passes for that
packet; a lower endpoint strictly above the deadline indicates a late
retained receipt. A wholly negative interval is inconsistent evidence.
A threshold straddle is unresolved. Between definite and possible misses
the report gives a deterministic interval for this run, not a statistical
reliability claim. A profile passes only if the upper count is at most its
budget, fails when the lower exceeds it, and otherwise stays unresolved.
Inconsistent timing invalidates the verdict. Input digests do not prove
capture authenticity or preregistration time.

## Replay the synthetic boundary case

```sh
PYTHONPATH=src python -m oma.pilot_deadline_io \
  docs/research/fixtures/pilot-deadline-plan-synthetic.json \
  docs/research/fixtures/pilot-deadline-observations-synthetic.json
```

All four packets eventually arrive; two have 900–1,100 µs envelopes
against the 1,000 µs deadline. The possible missed-deadline count is 0–2,
unresolved against one allowed. A separate test scales this to 998 timely
and two uncertain in a 1,000-packet run, with the same decision.
The test does not change receiver-delivered useful bits or the energy
denominator. An on-time useful-bit denominator would need its own
predeclared accounting and bounded tally.
