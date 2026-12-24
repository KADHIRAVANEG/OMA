# Workload weights and the energy-comparison boundary

## What a published switch metric answers

The current [ITU-T L.1310 (September 2024)](https://www.itu.int/rec/T-REC-L.1310-202409-I/en)
distinguishes equipment classes. Section 11.1, equations 11-1 and 11-2,
uses the non-drop throughput divided by a weighted set of power measurements
for router and switch energy efficiency. In Table 11-2 the three weights
are 0.1, 0.8 and 0.1; the access class uses 0%, 10% and 100% load, while
the data-centre class uses 0%, 30% and 100%. The standard's full procedure
also refers to ATIS-0600015.03.2023 and clause 7 measurement conditions.
These are class-specific equipment benchmarks, not OMA traffic histories.
Read the [recommendation, printed pp. 11-12](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-L.1310-202409-I%21%21PDF-E&lang=e&type=items).
We have not checked the complete referenced ATIS methodology.

Capacity divided by weighted watts is not necessarily the inverse of
energy per actual delivered useful bit over the common workload. In the
first physical OMA comparison, keep the rate, direction split, application
payload and measurement boundary matched. Characterizing a separate
maximum non-drop rate may be useful for selecting a feasible load, but
do not independently normalize the copper and fiber workloads to their
respective capacities and call them matched.

## An illustrative reversal with unequal capacities

Consider two fictitious steady switch-pair power curves. A carries at most
800 Mbit/s; B carries at most 1000 Mbit/s. Their respective total powers in
watts are 8 + 2u and 9 + u, where u denotes the fraction of each pair's own
capacity. Use the three 0%, 30%, 100% points and weights above only to
illustrate the algebra; none of these are measured switch results.

| Comparison | A | B |
| --- | ---: | ---: |
| Weighted watts at each pair's own relative loads | 8.680 | 9.340 |
| Capacity / weighted watts (Mbit/s/W) | 92.17 | 107.07 |
| Weighted watts at the common 0, 240, 800 Mbit/s schedule | 8.680 | 9.272 |
| Common schedule energy per delivered bit (nJ) | 31.91 | 34.09 |

The capacity-normalized index prefers B, whereas A consumes less energy
for the common delivered schedule. The latter assumes the stated useful
rates are all delivered, no transitions or other load costs occur, and
the weights are fractions of time. Its mean delivered rate is 272 Mbit/s,
not either capacity. Both comparisons are arithmetically consistent;
they answer different questions. No ranking is transferable to a real
switch or motherboard.

Before adding any workload-weighted figure to a report, predeclare the
workload, qualify every nonzero state separately, include linked-idle
energy when the observed workload includes idle time, and treat unsupported
or missing service as unqualified rather than zero traffic or zero power.
Keep rejected states visible. Do not call the pilot an ITU/ATIS compliance
test, or extrapolate a load distribution to the motherboard without data.

[RFC 2544, section 26.1](https://www.rfc-editor.org/rfc/rfc2544.html#section-26.1)
describes capacity benchmarking based on received test frames. A future
capacity characterization is a separate isolated-lab experiment; see
[RFC 6815](https://www.rfc-editor.org/rfc/rfc6815.html) for the prohibition
against applying those overload tests to a production network. Section 5
also cautions that the method is not validated for a multi-device path;
report any OMA switch-pair capacity rehearsal as our own scoped method.
No network benchmark is run by this document.

## Separate sensitivity using the frozen motherboard inputs

The fixed-profile [matched-link model](matched-link.md) is affine in
utilization. For weights w_j summing to one, its time-average utilization
is U = sum(w_j * u_j). The same fixed endpoint power coefficients apply
throughout this hypothetical schedule. Average power is therefore identical
to evaluating the affine expression at U. Under the ideal zero-error
service assumption, mean delivered rate is 57.6 * U Gbit/s. Divide mean
power by that rate, not by 57.6, and do not average instantaneous J/bit
across idle and loaded phases (idle has zero useful throughput).

At 15 cm, both loss gates pass under the frozen assumptions. Transferring
only the arithmetic weight patterns above, not measurements or equipment
classes, produces the following separate sensitivity. The last row uses
an invented high-load duty profile with 20% of time at zero and 80% at
full load.

| Illustrative fractions of time | Mean U | Mean useful ceiling (Gb/s) | Mean optical minus copper watts | Strict model ranking |
| --- | ---: | ---: | ---: | --- |
| 0.1 idle, 0.8 at 10%, 0.1 full | 0.18 | 10.368 | +0.013 to +0.148 | Copper lower |
| 0.1 idle, 0.8 at 30%, 0.1 full | 0.34 | 19.584 | -0.091 to +0.084 | Unresolved |
| 0.2 idle, 0.8 full | 0.80 | 46.080 | -0.390 to -0.100 | Optical lower |

The spread is a closed assumption interval, not a confidence interval.
These are not observed utilization distributions, empirical optical
advantages or valid ITU switch indices. A real workload may have
state-transition energy, non-affine power, asymmetric traffic, changes
in goodput, and different state occupancy between implementations.
No weighted schedule can rescue an unqualified channel (e.g. 35 cm
under the existing loss bounds). A schedule with no delivered bits
has no energy-per-bit result.

Replay the arithmetic and the existing model gate without changing the
frozen 20-case benchmark:

```sh
pytest -q tests/test_workload_energy_boundary.py
```
