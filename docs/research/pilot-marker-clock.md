# Bound relative clock translation before interpreting traffic phase

The [optional joint-direction diagnostic](pilot-duplex-phase.md) requires
a common clock or a defensible fixed translation. A short pair of
two-way marker exchanges can bound that translation without assuming
equal forward and reverse delay. This is not a synchronization algorithm
or the delay/offset estimate in [RFC 5905 §8](https://www.rfc-editor.org/rfc/rfc5905.html#section-8);
the RFC provides four-event vocabulary. The OMA method only uses causality
and does not send traffic.

Use unique markers with timestamps a (A sends), b (B receives), c (B
responds), d (A receives). Let s be added to B times to place them in A's
clock. With correct causal timestamp boundaries and no clock step,
a ≤ b+s ≤ c+s ≤ d. With exact observations, the offset lies between
a−b and d−c. With independent bounded timestamp intervals, existence
of correct local and remote order is necessary. For (lo, hi) endpoints:

- Require a.lo ≤ d.hi and b.lo ≤ c.hi.
- Lower candidate is a.lo − min(b.hi, c.hi).
- Upper candidate is d.hi − max(c.lo, b.lo).

These are the existence bounds on the stated integer grid: choose a.lo
and d.hi, then seek two ordered B timestamps inside
[a.lo−s, d.hi−s] and their own bounds. This also explains why impossible
local turnaround cannot be cured by a clock shift. If endpoint errors
have additional dependencies the box remains conservative; it is not
a statistical confidence interval.

Record the actual timestamp event and clock for taps and markers; for
example [Linux timestamping](https://docs.kernel.org/networking/timestamping.html)
distinguishes a send completion report from the transmit event. A report
that arrives after remote receipt may not satisfy the required causal
order. Do not pool clock domains or epochs. Bracket the accepted traffic
window with all markers outside it and set a maximum gap before capture.
The bracketing data **cannot** by themselves exclude an in-window step or
drift. Supply an independent fixed-translation witness for the bounded
window, or withhold the joint phase result and retain directional checks.
Do not count markers as useful traffic or leave them in accepted power
windows.

```sh
python -m oma.marker_clock_io docs/research/fixtures/marker-clock-synthetic.json
```

The invented exact markers give [−8,+7] and [−11,+3] µs, intersecting at
[−8,+3] µs. A nominal 97 µs separation can be exactly 100 µs and therefore
does not guarantee co-membership in a half-open 100 µs window. Substituting
an assumed ±2 µs bound would wrongly make overlap certain. These examples
do not describe the actual bench clocks, energy, PHY state, or receiver
service, and do not gate the first Gigabit shakedown.
