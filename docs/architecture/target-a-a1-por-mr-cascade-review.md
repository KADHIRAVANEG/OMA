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
