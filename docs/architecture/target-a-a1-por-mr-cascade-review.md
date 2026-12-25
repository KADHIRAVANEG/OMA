# Target A A1: separate POR-to-manual-reset cascade

**Proposed topology review only.** The [local POR guard
review](target-a-a1-local-por-guard-review.md) leaves
shared sink current and enable behavior unresolved. Rather
than tie multiple reset outputs to a single node, a separate
B-local reset input could carry the supplemental POR
condition. This removes the other reset outputs from that
particular net; it does not establish a qualified arm circuit.

## Candidate separation

The [MAX16161/MAX16162 Rev 4, pp. 7-8, 13, 16-18,
22](https://www.analog.com/media/en/technical-documentation/data-sheets/max16161-max16162.pdf)
and [LTC2962/2963/2964 Rev A, pp. 3-4, 8, 11
](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf)
support review of an active-low MAX16161 reset output driving
the LTC2962 manual reset (MR). The conceptual separate net
is:

    B3.3 -> local pull-up -> POR_MR <- MAX16161 RESET
                               |
                           LTC2962 MR

Neither the LTC2962 RST nor TPS3703 RESET output is connected
to POR_MR. The independent B and RX window qualification and
trial arm still have to constrain the final enable path.
A released electrical implementation must prove all power
states; this is a net-level candidate, not a tested circuit
or a change to the A1 pin register.

With LTC2962 VCC from B3.3, MR is an active-low input
with a weak internal pull-up. Its logic input specifications
apply for VCC = 2.25-5.5 V, and the low and high thresholds are
0.4 V maximum and 1.6 V minimum respectively. The MR current
row is 4-16 uA sourced at MR = GND. Pulling MR low asserts RST
and releasing MR allows the reset delay only if the four
monitor conditions permit it. RDIS must not defeat monitoring.

The MAX16161 3.00 V orderable candidate cannot enforce
B >= 3.135 V, but its nominal region overlaps the powered
LTC2962. A same-supply pull-up avoids a live external rail
forcing the guard output above its recommended 1.8 VCC maximum
during a collapse; above VCC = 2 V the 3.6 V ceiling applies.
It does not establish internal pin states when B is invalid.
The guard's reset-low row is 0.4 V maximum at a 3.3 V pull-up
through 10 kohm. Its application note recommends 100 kohm to
limit sink current; the row is not a characterized switch
model at every rail voltage and load.

## Conditional current and voltage screen

For a proposed 100 kohm +/-1% B-local pull-up and
3.135-3.465 V valid B supply, allocate an illustrative 5 uA
adverse board/fixture leakage separately from specified
part current. These are design budgets, not measurements.

The following load calculation conservatively charges the
maximum sourced MR current of 16 uA at its stated zero-voltage
test condition and an assumed additional 5 uA. The two values
are not a general MR current-vs-voltage characteristic.

| Node state used for the screen | Calculation | Result |
| --- | --- | ---: |
| Pulled to 0 V | 3.465 / 99000 + 21 uA | 56.00 uA |
| At 0.4 V | (3.465 - 0.4) / 99000 + 21 uA | 51.96 uA |
| Released, 1 uA guard leakage plus assumed 5 uA | 3.135 - 6 uA x 101000 | 2.529 V |

The released-state screen conservatively ignores any beneficial
MR internal pull-up. It gives 0.929 V margin above the 1.6 V
MR high threshold, conditional on the total 6 uA adverse
leakage bound holding. The total adverse leakage at exactly
1.6 V would be (3.135 - 1.6) / 101000 = 15.198 uA; equality
leaves no high noise margin. Guard reset-off leakage is 1 uA
maximum in its source table; the board share remains
unmeasured. Ground offsets, capacitive charging, probe
loading and leakage variation need their own budgets.

For perspective the source's single 3.3 V/10 kohm reset
test has 290 uA resistor current at 0.4 V. The proposed
cascade's calculated static load is smaller at that voltage,
but the source does not guarantee a reset-low level at this
different combination of supply, MR load and slew. Most
importantly, even the published 0.4 V low limit equals
the downstream 0.4 V maximum input-low limit: the
published limits alone give **zero allocated low noise
margin**. Do not call this interface closed or extrapolate
from a nominal transfer curve. Measure the full low-level
margin with applicable loading and ground difference, or
select an independently characterized interface with a
strict positive worst-case margin.

## Recovery order and explicit limits

The guard's 100 ms nominal reset timeout is 75-125 ms under
its specified conditions; the LTC2962 RST internal timing
selection (RT at VCC) is 160-240 ms. If all monitored rails
already qualify and MR stays low until the guard release, the
two successive timer contributions sum to 235-365 ms;
an independently later monitor qualification extends
the overall wait. This simple serial sum excludes the
rise-time until MR reaches its actual input threshold,
fault detection delay, receiver readiness and deliberate
arm. The 50 us guard delay is specified at 2.5% overdrive;
LTC2962 40 us comparator maximum is at 10% overdrive, and
MR-to-RST assertion maximum is 1 us with the monitor
operating under its stated conditions. None bounds the
complete assertion path through an arbitrary B ramp.

Do not drive or infer an enabled trial from RST below the
LTC2962 characterized MR supply range. Retain separate
B-local LED inhibit, independent all-rail arm gating, input
safe-idle and invalid-state tests. Verify POR_MR and RST
independently across all power orders, actual voltage slews,
low-level ground/trace offsets, a qualified monitor release,
brief invalid rail excursions, and a later explicit trial arm.
No lab access or physical qualification is available, and
no fabrication decision follows from this source screen.


## Alternate open-drain guard with a positive static low-level margin

The [MAX6822SUK+T product listing](https://www.analog.com/en/products/max6822.html)
and [MAX6821-MAX6825 Rev 4, October 2019, pp. 1-3 and 5-8](https://www.analog.com/media/en/technical-documentation/data-sheets/max6821-max6825.pdf)
identify a listed design option to evaluate against the previous
zero-margin interface. Unlike the push-pull variants, MAX6822 has an
active-low open-drain reset output. The listed S threshold is 2.93 V
nominal, 2.83-3.02 V over -40 to +125 C. It provides a distinct
supplemental B-local supervisor, not a substitute for the independent
B policy window (3.135-3.465 V). It does not have the MAX16161's
conditional zero-supply output guarantee.

In the alternative, retain the separate POR_MR net and B-local
100 kohm +/-1% pull-up. For the SOT23-5 part, the source shows:

| Pin | Review connection |
| --- | --- |
| 1, active-low RESET | POR_MR, LTC2962 MR only |
| 2, GND | B-local return |
| 3, active-low MR | Its own B rail, inactive for this review |
| 4, WDI | Unconnected, to disable unused watchdog |
| 5, VCC | Actual monitored B rail, local decoupling |

This is not a schematic release. In particular, the watchdog is
disabled by leaving WDI floating only if actual leakage is at most
10 uA and load capacitance at most 200 pF (p. 6); tying WDI low
instead could generate repeated watchdog resets. The physical
footprint, stock, assembly and power-state behavior have not been
qualified. No outside rail is connected to the reset output.

### Reference conditions and load budget

The MAX6822 source's asserted low limit is 0.3 V at 100 uA
sink for VCC >= 1.2 V; another row permits 1.2 mA at
VCC >= 2.55 V. These explicit conditions avoid relying on
the MAX16161's single 3.3 V through 10 kohm test when B
is in its valid region. Use the more conservative 100 uA
reference across the LTC2962's powered MR range (2.25-3.465 V).
The LTC2962 threshold remains 0.4 V low maximum and 1.6 V
high minimum. The 0.3 V source limit therefore leaves a
nominal allocation of 0.1 V for all unfavorable ground
difference, noise and other loss. For example, if those
effects are bounded to 50 mV, the remaining low margin is
50 mV. Equality at 100 mV disturbance is not positive margin.

Retain the earlier conditional load budget of 16 uA MR
source current (specified at MR = 0 V) plus 5 uA adverse
fixture/board current. At B = 3.465 V and R = 99 kohm,
the calculated sink load is at most 56 uA at 0 V, leaving
44 uA relative to the 100 uA reference. At 0.3 V it is
52.97 uA. The current bound is a screening assumption,
not a measured I-V curve over the whole logic transition.
The actual load and rail slew must be checked; the source
voltage limit is not a model of arbitrary output resistance.

On release above the guard's threshold, bound its adverse
leakage to 1 uA (source row VCC > VTH) plus the 5 uA
fixture allowance. As before, omit beneficial MR pull-up.
At the lowest possible S falling threshold, 2.83 V, the
steady node screen is at least 2.83 - 6 uA * 101 kohm =
2.224 V, leaving 0.624 V above MR high. This is a
conservative hypothetical release-supply bound, not a
guaranteed rising threshold. At the valid B minimum of
3.135 V the analogous node is 2.529 V.

The analytical resistor bounds at the stated load and
leakage assumptions are useful for alternative component
selection. With a further 0.2 V high-level margin reserved
and 1% resistor tolerance, the lower nominal bound is
3.465 / (100 uA - 21 uA) / 0.99 = 44.30 kohm; the upper
nominal bound is (2.83 - 1.8) / 6 uA / 1.01 = 169.97 kohm.
Use strict interior values if allocating positive residual
margin. The 100 kohm choice lies within both conditional
bounds. The range is not a parts release: loading,
capacitance and intermediate-power behavior are independent
constraints. The following replay uses exact arithmetic for
the low and high load budgets.

```python
from fractions import Fraction as F

b_max, b_release_min = F("3.465"), F("2.83")
r_min, r_max = F(99000), F(101000)
ua = F(1, 1000000)
i_load = b_max / r_min + 21 * ua
v_release = b_release_min - 6 * ua * r_max
r_nom_lo = b_max / (79 * ua) / F("0.99")
r_nom_hi = (b_release_min - F("1.8")) / (6 * ua) / F("1.01")
assert i_load < 100 * ua
assert v_release > F("1.8")
assert r_nom_lo < 100000 < r_nom_hi
assert F("0.3") + F("0.05") < F("0.4")
print(float(i_load / ua), float(v_release))
print(float(r_nom_lo / 1000), float(r_nom_hi / 1000))
```

### Trade-off and remaining verification gates

The variant permits a more defensible *powered static*
low-level reference than MAX16161, at the cost of losing
the latter's down-to-zero claim. The MAX6822 limits
provide a meaningful overlap between its asserted low
behavior and the LTC2962 MR-characterized supply region.
Below 1.2 V (-40 to +125 C), do not infer an asserted
MAX6822 output: B-local pull-up and any stored charge
must not enable the trial; the independent physical
inhibit remains necessary. The S suffix cannot itself
prevent release below the B policy floor, has no OV
monitor, and has a typical-only hysteresis row.

The guard reset timeout over -40 to +85 C is 140-280 ms.
For the reviewed LTC2962IUD temperature grade, with
160-240 ms internal timeout, this gives a 300-520 ms
serial timer contribution if all monitor conditions are
already valid. The guard's wider -40 to +125 C interval
is 100-320 ms; only with a separately qualified H-grade
LTC2962 and all other parts qualified for that wider
range would the analogous sum be 260-560 ms. Do not interpret these sums as an
upper bound on total startup: actual MR rise time,
monitor qualification, arm and receiver readiness
remain separate. The MAX6822 delay at 100 mV overdrive
and its transient rejection graph are typical only;
neither can close the brief invalid-rail gate.

Evaluate this alternative first for the powered static
POR_MR interface, preserving the earlier design's separate
inhibit requirements. Verify actual reset-low level and
source/sink budget, WDI isolation, B ramp/blackout behavior,
POR_MR rise and release order, and independently safe LED
and translator arm during invalid/partial power. Neither
candidate establishes that the assembled prototype is
qualified or fabrication-ready.
