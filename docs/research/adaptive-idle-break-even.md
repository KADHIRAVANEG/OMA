# When idle duration, rather than average load, changes an energy decision

This is a separate synthetic sensitivity screen. The frozen 32 Gb/s matched
link study assumes a fixed endpoint profile and remains unchanged.

## Prior art

Benyahya et al., [*MOSAIC: Breaking the Optics versus Copper Trade-off with a
Wide-and-Slow Architecture and MicroLEDs*](https://doi.org/10.1145/3718958.3750510),
SIGCOMM 2025, [author-hosted text](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/08/benyahya25mosaic.pdf), differentiates
a physical microLED prototype from projected production modules. Accessed
23 December 2026. The findings are useful context, not OMA calibration:

| Paper scope | Reported evidence | Why it is not the OMA experiment |
| --- | --- | --- |
| §§6–7.1, Figs. 9, 11–12 | Fabricated array of 100 channels; 25 used at a time for transmission tests, e.g. 2 Gb/s per channel over 20 m | Distinct optics, reach, array size and BER criteria; not 800 Gb/s demonstrated end-to-end energy |
| §7.1, Fig. 13 | Separate 10 Gb/s Ethernet prototype over 10 m, six data channels and five SECDED parity channels | Fault-tolerance demonstration; not equal-power copper/fiber validation |
| §5, Fig. 8 | Production estimates: two pluggable optical endpoints 10.6 W versus 24 W conventional optical system; about 55.8% lower | Estimates rather than measured paired endpoint energy; passive copper excluded from that power comparison |
| §4.3 | Queue-dependent activation/deactivation of parallel channels using separate clock/control | Architectural prior art for adaptive power, not measured transition losses or a new mechanism claimed by OMA |

At the alternative short host-interface boundary, Fig. 8's per-end optical
estimates are 3.1 versus 9.8 W (about 68.4% lower). Do not treat either
percentage as a universal benefit of optics versus copper, or divide the
projected module power by the separately demonstrated prototype's data rate.
MOSAIC already discusses power-proportional operation and control; OMA's
contribution must be specific and independently tested, not priority claims
about those concepts.

## Sensitivity: fixed-profile versus low-power gaps

Consider a ready-idle link and a candidate lower-power state with otherwise
identical transmitted and delivered service. Let a genuinely available idle
gap have duration g. Reserve t for entry and restoration of service. While
in the lower-power state, let power reduction be dP. Let C be the incremental
energy due to transitions relative to staying ready during the reserve.
For a gap that can accommodate the full reserve:

```text
saving = dP × (g − t) − C
strict saving requires g > t + C / dP, if dP > 0.
```

The reserve earns no steady-state saving; C must exclude energy already
accounted for, to avoid double counting. With independent rectangular
bounds (not confidence intervals), subtract the upper transition cost
from the product of the lowest power reduction and shortest available
sleep; use opposing corners for the upper saving. If even the longest
reserve does not fit, withhold qualification. A gap crossing zero net
saving remains unresolved.

Invented example: 500 mW reduction, 100 µs reserve, 100 µJ incremental
transition cost. Break-even is 300 µs. Hold total active and idle duration
at 4 ms each and assume identical useful delivery in both cases.

| Idle layout | Exact idealized result | Conservative offline selected saving |
| --- | --- | --- |
| One gap of 4 ms | 1.85 mJ saved if gated | 1.85 mJ (231.25 mW over the 8 ms window) |
| Twenty gaps of 0.2 ms | 50 µJ lost per forced gating | 0 mJ; no gap selected |

The live policy would not know the future gap lengths in general.
The runnable oracle selects only gaps whose lower saving bound is
strictly positive; it is **not** an online controller. The values
are invented, not MOSAIC parameters, an OMA device, or measured
service. The comparison does not rank copper against optics. It shows
why even equal mean load need not determine energy when a power-state
policy is changed. Test transitions and service deadlines independently
before including such a policy in a measured comparison.

Run the exact synthetic controls, including integer-corner verification:

```sh
PYTHONPATH=src pytest -q tests/test_idle_gating.py
```

Keep this separate from the first Gigabit bench; compare the as-configured
fixed service and power states first. A later adaptive-state experiment must
record actual idle/queue behavior, both ends' transition energy, restore
delay, packet delivery and any changed latency or error criterion.
