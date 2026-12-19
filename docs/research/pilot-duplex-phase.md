# Matching each direction does not match their relative timing

After the standalone [sender-burst screen](pilot-sender-burst.md) passes,
an optional diagnostic asks whether differently timed A→B and B→A
workloads can put a different peak load on shared electronics. This is a
short-trace method, not an acceptance requirement for the first hardware
session. Never add opposite directions to determine a per-direction MAC
ceiling or replace delivered-service accounting.

Prespecify a common observation boundary and exact directional profile.
Keep each direction's useful bytes, spacing and pacing fixed; vary only
relative phase, with run order balanced independently. Use contemporaneous
traces from one run and a common clock or a defensible bound on a single
fixed relative clock offset throughout the window. Do not align the first
packets, and do not apply the same offset independently to each event.
This diagnostic does not handle drift or event-specific timestamp jitter.
If those cannot be neglected or separately bounded, withhold the joint
result and retain the independent direction checks.

Require complete guarded coverage of a common interval for every allowed
offset and fixed membership of the event roster. The replay rejects
uncertain boundary events rather than clipping them. Event keys must be
unique within each direction but may repeat across directions; opposite
directions may legitimately have simultaneous events.

## Exact peak under shared offset

For integer width W, two timestamped starts fit one half-open window
only if their separation is less than W. A subset of events fits if its
largest separation does. With all supplied events inside a fixed common
interval of length at least W, any fitting subset can be enclosed by a
window inside that interval. Within a direction the times move together,
so only cross-direction pairs can change compatibility. For each such
pair with local times x (A→B) and y (B→A), integer shifts into compatibility
start at x−y−W+1; shifts leave it at x−y+W. Between those breakpoints
the feasible subsets and their weighted peak are unchanged. Evaluate the
lowest permitted shift and each entry/exit inside the bound. This is
exact on the stated integer grid, not a confidence interval. Cross-pair
work still grows with trace size; the replay is for short normalized
traces, not production trace processing.

## Replay

```sh
python -m oma.duplex_phase_io docs/research/fixtures/duplex-phase-synthetic.json
```

The invented 2 ms trace sends four 256-byte events per direction. With
a 100 µs window and a ±2 µs fixed clock offset, each direction's peak is
512 bytes. The staggered fixture's combined peak is 512 bytes. Moving
its second direction 500 µs earlier raises the joint peak to 1,024 bytes
with the same marginal peaks. The invented 768-byte common cap therefore
distinguishes them without a change in directional rates.

This is offered payload timing, not frame occupancy or real power.
The [IEEE task-group overview, slide 5](https://www.ieee802.org/3/cg/public/adhoc/fitzgerald_0815_10baset1l_low_power_idle.pdf#page=5)
describes why timing of both directions might matter for 1000BASE-T
quiet entry. Neither a sender event gap nor this peak proves that
Low Power Idle was requested or occupied. Keep
[observed EEE configuration](pilot-eee-profile.md) and any independently
verified power or PHY state separate. Do not extrapolate to optics.

An optional [causal marker screen](pilot-marker-clock.md) provides a candidate
bound without assuming equal forward and reverse transit times.
