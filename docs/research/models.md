# Analytical model definitions

Python 3.12+. Internally: meters, seconds, bits/s, watts, joules; loss in power dB.
`channels` counts lanes for electrical links and WDM wavelengths for optical links.
`rate_bps` is encoded bits/s/channel; symbol rate needs modulation-format information
not currently modeled. No hidden parameter defaults exist in `Link`.

For length L and group index n, propagation delay = L n / c with exact vacuum
c = 299792458 m/s. Both media use configurable n (electrical effective group index
approximates trace velocity). Unit helpers convert seconds to ns and dB power loss
to ratio 10^(−loss/10).

Electrical loss = fixed + coupling + L α_ref (f/f_ref)^exponent.
The power law is a user-supplied surrogate, not an electromagnetic model. Optical
loss = fixed + coupling + L α; coupling is total end-to-end coupling loss, not
per connector. Optical launch/receiver limits are summarized by `loss_budget_db`.
Above the budget the link is unavailable. Loss does not otherwise predict BER.
For the optical law and electrical cases with zero distributed loss, unity
frequency scaling, exponent zero or exponent one, the gate uses the exact
rational values of the stated decimal inputs. For example, fixed 0.1 dB plus
0.2 m at 1 dB/m meets a 0.3 dB budget exactly (the previous binary sum was
0.30000000000000004 and incorrectly disabled the link). A strictly smaller
budget is still rejected; no arbitrary tolerance is introduced. The exported
margin is computed from that same rational difference before conversion to
float. Other electrical exponents retain the numerical power-law approximation;
this is not an exact boundary certificate for arbitrary fractional powers.
No measured loss or optical receiver qualification is implied.

Raw bandwidth R = channels × rate. Service bit rate S = R × si_efficiency.
Signal-integrity penalty is a configurable effective service-rate reduction,
not a prediction derived from electrical loss. Use optical SI efficiency 1 unless
an explicit implementation penalty is intended. WDM multiplies raw capacity; it
does not remove power, coupling, arbitration or switching costs.

For packet wire length N bits and bit error probability b, packet success
q = (1−b)^N, computed stably with log1p. Unlimited idealized retries and failed
attempt overhead h give retry stall factor k = 1/[1+(1−q)hS/N].
Transmitted wire attempts per second T = S × utilization × effective availability × k.
Useful delivered payload U = T × protocol_efficiency × q.
Availability is externally specified, then gated by loss budget and `failed`.

Expected successful packet latency conditional on operation is
[N/S + propagation + TX + RX + equalization + configured link switching +
(1−q)h]/q. This includes packet serialization and repeat attempts; it is not
first-bit propagation latency. No queuing or unavailable-period delay is inferred.
The throughput model permits pipelining, so it is not inverse packet latency.

Power P = idle + utilization(active−idle) + laser + equalization power.
Active/idle excludes the separately accounted laser and equalizer. Power is the
whole modeled link (both endpoint electronics). It remains provisioned during
outages; laser stays on at zero utilization. Converter/controller/tuning power
must be included in active and idle parameters by the scenario author.
Energy/wire bit = P/T; energy/useful bit = P/U. Zero denominators produce null,
never zero energy. Latency is null for unavailable or zero-success/service links.

Graph analysis routes deterministic shortest-hop paths. Each undirected edge has
the representative link capacity; shared topology additionally constrains the
whole medium. All connected demands scale uniformly by the worst overload.
This is a feasible fluid allocation, not fair scheduling or a packet simulation.
Uncongested path latency sums serialization and propagation per hop plus an
explicit intermediate-node switching delay. Failures remove edges before routing.
A mixed scenario evaluates both technologies independently; its graph is an
optical shared-fabric abstraction, not a heterogeneous hardware simulation.

Distance sweeps cover 0–1 m in 0.01 m steps with other values fixed. Reliability
sweeps cover 25 logarithmically spaced BER values from 1e-15 to 1e-3, retaining
availability, packet length and other parameters. Both are exported to CSV. Break-even
reports the first sampled point with lower optical energy/useful bit and no lower
useful throughput; it is not an interpolated crossover or a cost/manufacturing
feasibility threshold. Raw example charts compare configured operating points;
only break-even normalizes raw bandwidth and traffic/reliability conditions.

### Reproducible comparison selection

The legacy benchmark summary now identifies its two input scenario names,
link IDs and filenames relative to the input directory, together with its
selection policy. Without flags it retains the original sorted filename then
link mapping order (the first electrical and first optical link). That policy
can change the result when filenames change, even if their contents do not.
To predeclare the pair, use both case-sensitive selectors:

```sh
PYTHONPATH=src python -m oma.cli benchmark scenarios --output results/explicit-pair-run \
  --electrical short-electrical cpu-gpu --optical short-optical cpu-gpu
```

These select by declared scenario and link identity, not file position.
Incorrect or incomplete selectors fail before outputs are written. In an
invented equal-service comparison at 1 Gb/s, a 2 W copper example and optical
examples at 1 W and 3 W gave first qualifying grid point 0.0 m or no qualifying
point solely by renaming the 3 W scenario file under the legacy default.
Explicit selection retained the 1 W comparison across that change. This
demonstrates input attribution, not a measured energy result or an inferred
physical crossover. The frozen matched-link study is separate.

The normalized comparison uses a single aggregate raw rate from the
electrical baseline. The optical per-channel rate in the parameters is a
nominal quotient for attribution; floating-point division and multiplication
need not recover that exact aggregate. In a synthetic 25 Gb/s comparison,
11 optical channels would reconstruct 24,999,999,999.999996 b/s from the
rounded quotient. Previously this negligible numerical difference could
withhold every sampled point despite equal declared service and lower optical
power. The summary now identifies the common aggregate rate and evaluates
both sides against it. It still rejects genuinely lower useful throughput,
including loss or signal-efficiency differences; it does not use an epsilon
to relax the comparison. Ordinary scenario exports remain configured-rate
evaluations.


### Isolate each report bundle

The legacy CLI requires a fresh or empty output directory for each run or
benchmark. It refuses a nonempty directory without deleting or updating
earlier evidence. In an offline reproduction, a benchmark with the
short-electrical and short-optical scenarios generated a break-even summary
and both scenario JSON files. Removing the optical input and rerunning into
the same directory previously succeeded, replaced links.csv with a
copper-only row, and retained the old optical JSON and break-even summary
byte-for-byte. Those files did not describe the second input roster.

Use a different output directory to repeat or restrict a benchmark. A fresh
copper-only run must contain no optical scenario JSON and no break-even
summary. An unsuccessful or interrupted generation is not a completed
report bundle; retain it separately and start a fresh run. This change
prevents sequential reuse, not concurrent writes to the same empty path.
It does not change the model equations or frozen matched-link report.
