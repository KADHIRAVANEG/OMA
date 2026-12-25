# Target A A1: consolidated dual-window monitor candidate

**Static review only.** This does not change the existing connection
register, close any physical gate, or authorize hardware wiring.
The separate LED arm switch and unfiltered B3.3 monitor remain necessary.

The [prior power-state review](target-a-a1-power-state-review.md)
left the actual MCU A5 threshold divider bias and the combination of
separately powered RESET outputs unresolved. An alternate replaces the
A5 and filtered RX3.3 window monitors with one B3.3-powered
[LTC2962IUD#PBF, ADI Rev A, pp. 2-4, 8-9, 11-16](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf).
Its four comparators can independently select positive adjustable
(undervoltage) or negative adjustable (overvoltage) mode. Figure 6
confirms the positive-rail overvoltage polarity with a ground-referenced
divider. Use four independent dividers for straightforward review,
rather than a shared three-resistor ladder. No connection to the
MCU's supply output except its own high-impedance sensing network.
The common RST reports all four comparator states, but not which
channel tripped. This reduces two local reset pull-ups to one, **not**
complete qualification of all three rails.

## Proposed pin-level review

| LTC2962 IUD 16-pin top view | Candidate connection |
|---|---|
| 1 RDIS | B3.3 (normal reset enabled; never ground in trial) |
| 2 MR | Local B3.3, or reviewed normally-valid local inhibit input |
| 3 DVCC | Ground (open-drain mode) |
| 4 VCC | Unfiltered B3.3, 100 nF minimum local bypass |
| 5 RST | B-local monitor qualification node only; not direct LED_ARM or OE |
| 6 GND | Local signal return |
| 7 RT | VCC (fixed nominal 200 ms recovery timeout) |
| 8 PG4 | GND, -ADJ |
| 9 PG3 | REF, +ADJ |
| 10 PG2 | GND, -ADJ |
| 11 PG1 | REF, +ADJ |
| 12 REF | Mode programming, no added PG capacitance |
| 13 V4 | Filtered RX3.3 upper divider tap |
| 14 V3 | Filtered RX3.3 lower divider tap |
| 15 V2 | Actual MCU A5 upper divider tap |
| 16 V1 | Actual MCU A5 lower divider tap |
| 17 exposed pad | Local ground per package review (source permits no PCB connection) |

Pin numbers are from the 16-pin package drawing, not the 20-pin variants.
Table 1 permits the REF and GND endpoints to select +ADJ and -ADJ.
The mode is sampled at startup. Never use the active-low reset-disable
pin for a normal arm function. Fixed timeout is specified 160-240 ms
under the table conditions and is not proof of receiver readiness.

## Threshold enclosure

The adjustable comparator reference is specified 497.5-502.5 mV and
monitor input current +/-15 nA at 0.5 V in adjustable mode under the
datasheet table conditions. Propose a **total** signed tap-current budget
of +/-100 nA, including the comparator and board leakage at threshold,
and +/-0.25% total resistance error on each element, including
temperature, aging, assembly and tolerance. These combined budgets are
acceptance targets, not established part/PCB properties. The board
must qualify leakage, effective resistor values and local ground-drop
uncertainty before using the enclosure; ground error is not separately
allocated here. If current drawn from the divider tap into the sense input is positive,
KCL gives

    Vrail = Vth*(1+Rtop/Rbottom) + Isense*Rtop.

Use independent extrema of the reference, resistance and current
bounds. The reference and bias are affine with one another fixed;
the expression is monotone in each resistance at fixed other terms
and its extrema occur at corners.

| Tap (10 kohm bottom each) | Nominal top | Conditional static threshold |
|---|---:|---:|
| A5 undervoltage | 86.6 kohm | 4.775724-4.884644 V |
| A5 overvoltage | 93.1 kohm | 5.096837-5.213558 V |
| RX3.3 undervoltage | 53.6 kohm | 3.145454-3.214774 V |
| RX3.3 overvoltage | 57.6 kohm + 698 ohm | 3.377545-3.452503 V |

A5 is a policy window 4.75-5.25 V, not a measured MCU rail.
A hypothetical steady qualification subrange 4.90-5.08 V fits
strictly inside all static thresholds. The RX policy is 3.135-3.465 V;
the [conditional ADP7102 passive-filter enclosure](target-a-a1-regulator-filter-review.md)
with 5 mV bounded source deviation (3.216551-3.339397 V) also fits,
but the lower clearance is only about 1.777 mV. The code rounds the
assumed lower down and upper up. At 1% total resistance error or a
1 uA tap-current budget this screening result no longer establishes
both guards and no-false-trip range. No physical output readiness
or continuous in-band voltage is inferred.

If the 100 nA bound is also separately established over the whole
powered rail range, the two divider loads total at most 105.56 uA
for either rail at its allowed upper edge. Count the RX dividers
inside, not on top of, the proposed 15 mA total filtered load budget;
if other loads exhaust that budget, repeat the filter enclosure.
The datasheet input-current number is not a guarantee over an
entire arbitrary rail waveform.

Reproduce the corner arithmetic and independent nodal controls:

```sh
python -m oma.a1_dual_window
pytest -q tests/test_a1_dual_window.py
```

## Remaining integration holds

- The monitor runs from B3.3 (specified VCC 2.25-5.5 V). A5 may be
  live when B is off: the source's input absolute maximum is not a
  powered-off leakage guarantee. Divider resistance limits current,
  but actual injection, B back-bias and behavior at intermediate
  supply levels remain open. No assumption of zero leakage.
  For illustration, with A5 <= 5.25 V and nonnegative sense nodes,
  the two intact top resistances bound total positive A5 feed into
  the dividers by 5.25/(86600*0.9975)+5.25/(93100*0.9975) =
  117.308 uA. If all of it could reach an otherwise unpowered B
  node with only the prior 2222 ohm maximum bleed, the static
  upper enclosure would be 0.261 V, not below the TXU 0.1 V
  disconnect criterion. Even in this simplified worst-feed model
  Rbleed would have to be strictly below 852.46 ohm to establish
  <0.1 V, before additional sources and transients. This is a
  conditional path-budget warning, not evidence of actual clamp
  behavior, a selected bleeder or a power-off prescription.
- The unfiltered B window still needs a separate monitor. RST is
  internally pulled weakly to B; the source bounds this pull-up
  current at 4-10 uA under its test conditions. If wired with the
  TPS3703 reset node, account for that current plus any external
  pull-up, logic and other leakage at its 15 uA VPOR sink condition.
  Do not tie reset outputs to independent live rails. No shared
  pull-up, deliberate arm latch, or TXU OE interface is selected.
- Comparator propagation delay maximum 40 us applies at 10% overdrive;
  this is not a dynamic limit for smaller threshold excursions.
  At RX nominal 3.18/3.4149 V thresholds the corresponding 10%
  examples are 2.862/3.75639 V, outside the receiver policy range.
  Filtered short glitches need calibrated common-timebase rail
  observation, not merely a quiet reset log.
- Startup, holdoff, sensor bias, boot and brownout coverage, actual
  threshold/arm/optical behavior, regulator/filter interactions and
  all six verification gates remain open. No new hardware selected
  for purchase or fabrication.

## Sense-tap measurement loading

An otherwise suitable voltage probe can change static qualification.
For example, the [Tektronix P6139B/P5050B instructions, p. 2](https://download.tek.com/manual/P6139B-P5050B-User-071271001.pdf)
specify DC system input resistance 10 Mohm +/-0.5% with the
compatible instrument, and P6139B input capacitance under 8 pF.
This is a source example, not confirmed equipment inventory.
The probe return must be the same verified local reference; an
earth-referenced probe must not be floated. This is not an
instruction to attach probes to powered equipment.

A resistive probe placed at a divider tap adds Vth/Rprobe
to the current drawn from that tap. With the earlier divider
model the additional rail-referred threshold shift is

    Vshift = Vth*Rtop/Rprobe.

Its maximum in the RX lower-threshold case occurs with
Vth=0.5025 V, Rtop=53734 ohm and minimum probe resistance
9.95 Mohm: +2.714 mV. The previously computed maximum
unloaded threshold 3.214774 V rises to about 3.217488 V,
above the conditional 3.216551 V minimum rail. Thus the
positive 1.777 mV model margin becomes -0.937 mV with this
load: containment is no longer established. That does not
predict an actual false reset.

For this exact model, a probe's *guaranteed minimum* effective
DC resistance must be strictly greater than 15.197 Mohm
merely to preserve positive lower clearance, or greater
than 21.148 Mohm to leave 0.5 mV. These requirements do not
include capacitive loading, calibration uncertainty, ground
offset or other parasitics. Input resistance is not inferred
from an instrument's bandwidth or a nominal attenuation label.

Prefer qualification at the actual low-impedance RX supply
and monitor output while the precision tap is not loaded.
If a tap must be characterized, use an independently reviewed
measurement chain whose total loading and reference uncertainty
are included in the circuit budget; record whether the probe
is present for every result. A compensated, bandwidth-rated
probe still needs a dynamic loading review and a common
timebase. A quiet reset output does not prove continuous
in-band rail operation. Do not algebraically correct a measured
dynamic reset waveform from the DC loading formula.

The conditional arithmetic and an independent loaded nodal
solution can be reproduced without hardware:

```sh
pytest -q tests/test_a1_probe_loading.py
```

No actual scope, probe, lab access or physical performance
is established by this control.

## Higher-impedance A5 taps: a bounded feed alternative

The first two A5 dividers leave too much possible feed through
their upper resistances to establish the B-off condition in
the simplified bleed-only screen. A **candidate alternate**
changes the A5 taps alone (not either RX divider or wiring
register): 348 kohm / 40.2 kohm for UV, 374 kohm / 40.2 kohm
for OV. The intended ratio remains close to the earlier
design while upper-path resistance increases by about four.
This is not a selected fabrication circuit.

[Vishay TNPU e3, document 28779, 04-Mar-2025, pp. 2-3 and 6](https://www.vishay.com/docs/28779/tnpue3.pdf)
lists TNPU1206 E24/E192 parts at 0.05% initial tolerance
with 5 ppm/K TCR across its 100 ohm to 511 kohm range.
The proposed 348k, 374k and 40.2k values fit that option.
The part-number coding in the document suggests
TNPU1206348KAZEA00, TNPU1206374KAZEA00 and TNPU120640K2AZEA00
as candidate ordering strings; availability and exact parts
are not established, and no procurement is authorized.
For an assumed film-temperature range 0-85 C relative to
the 20 C TCR test reference, initial tolerance plus TCR
uses at most 0.0825%. The 1000 h endurance test at
70 C rated dissipation adds a separate 0.05% R + 0.01 ohm
criterion. A conservative addition under these limited
conditions leaves about 0.117% of the proposed 0.25% total
allowance for other effects. The endurance row is not a
guarantee for combined humidity, assembly, temperature,
and lifetime exposure; verify the actual resistance budget.

High impedance also requires a tighter **total** signed
sense-current acceptance of +/-50 nA at threshold, rather
than the earlier +/-100 nA. The LTC2962 source's +/-15 nA
at 0.5 V leaves only 35 nA for board and measurement paths.
For example, a single leakage path from 5.0 V to a 0.5 V
tap would need effective resistance above 128.6 Mohm to
consume less than that remainder. Multiple paths must be
budgeted together over the proposed environmental range.
No such PCB isolation or current bound has been measured.

| Conditional static metric | Earlier A5 | Higher-impedance A5 |
|---|---:|---:|
| UV threshold interval | 4.775724-4.884644 V | 4.765380-4.891748 V |
| OV threshold interval | 5.096837-5.213558 V | 5.084245-5.219680 V |
| Upper positive feed through both tops, A5 <= 5.25 V | 117.308 uA | 29.197 uA |
| B equilibrium upper, 2222 ohm bleed, all top feed to B, no other source | 0.260658 V | 0.064875 V |

The conditional 4.90-5.08 V steady subrange lies inside
all higher-impedance thresholds, though high-side clearance
is only about 4.245 mV. At the original +/-100 nA budget
the higher-impedance screen fails; reducing feed is not
a free improvement. Also, a nominal 10 Mohm sense-tap probe
with 9.95 Mohm minimum resistance can shift the higher
UV threshold upward by 17.619 mV, larger than its conditional
8.252 mV low-side steady clearance. The
[probe-loading control](#sense-tap-measurement-loading)
still applies; review total loading, not probe bandwidth alone.

For the intact top resistances and nonnegative taps,
the conditional total source feed is bounded above by
5.25 times the sum of their minimum conductances. In the
single unpowered B-node equilibrium with 2222 ohm maximum
bleed, the remaining **other feed** must be strictly less than
0.1/2222 - 29.197 uA = 15.808 uA to preserve B <0.1 V.
An assumed additional 10 uA yields 0.087095 V; 20 uA yields
0.109315 V and does not establish containment. This is an
all-top-feed upper bound regardless of how the actual
sense clamp distributes current; it is not a physical
leakage, TXU disconnect or dark-state measurement. Any
negative tap, shorted top resistor, other powered path,
different bleed, stored charge or active regulator invalidates
the stated model. Independent power-off path review and actual
measurements are still required for B and RX separately.

Reproduce the exact rational corner calculations:

```sh
python -m oma.a1_a5_offfeed
pytest -q tests/test_a1_a5_offfeed.py
```

No arm circuit, gate closure, hardware purchase, or dynamic
qualification follows from this conditional alternative.

## Qualifying the nA tap-current budget

The higher-impedance divider candidate assumes total signed
current into the tap, apart from defined divider currents,
within +/-50 nA at the threshold. The LTC2962's specified
input-current condition accounts for up to 15 nA; the proposed
board and attached measurement-path budget is the remaining
35 nA. These are separate from the microampere B-off feed
budget and cannot be inferred from a continuity test.

A nonintrusive estimate by KCL would subtract two large
divider currents:

    Iresidual = (Vrail - Vtap)/Rtop - Vtap/Rbottom - Iprobe

Here Iprobe represents independently bounded added measurement
current at the *same* actual operating condition. If the probe
changes the condition, the corrected arithmetic does not
establish the unobserved unprobed behavior. The sign convention
is current drawn from a tap into non-divider paths. Use signed
bounds for all terms rather than assuming the midpoint is the
truth.

For an invented zero-residual 348 kohm / 40.2 kohm divider at
0.5 V tap, nominal rail is 4.828358 V and each divider current
is about 12.438 uA. Even with perfectly known voltages,
independent +/-0.25% total resistance uncertainty gives a
residual enclosure [-62.189,+62.189] nA. This cannot establish
the 50 nA limit. Hypothetical actual resistance characterization
to +/-0.02%, rail voltage bounds +/-1 mV, and tap voltage bounds
+/-0.2 mV reduce that specific example to [-13.399,+13.398] nA.
These are not the selected meter's specifications or demonstrated
measurement capabilities. A 10 Mohm tap load itself draws about
50 nA at 0.5 V; unallocated probe paths invalidate the comparison.

The alternative is a lab-reviewed direct low-current characterization
of a representative board/tap fixture at the relevant bias,
temperature and power states. The
[Keithley 6485 specification, p. 3](https://download.tek.com/datasheet/6485.pdf)
is a candidate instrument reference, not inventory: its 200 nA
range has one-year accuracy of +/- (0.2% of reading +10 pA)
at 18-28 C, 0-70% RH with 1 PLC integration and specified
warm-up. At 50 nA that term is 0.11 nA, before fixture, bias,
zero drift and voltage perturbation. The stated input burden
under 200 uV also needs review against actual forced tap
potential and the source impedance; it is not zero. The
different speed/noise specifications do not establish 4 us
waveform or transient coverage.

Follow the [Tektronix low-level measurement guidance concerning
guarding, generated current, leakage and settling](https://www.tek.com/en/documents/product-article/keithley-low-level-measurements-handbook---eighth-edition).
A future supervised fixture should record the instrument and
calibration identity, actual bias, range, integration and
environment, fixture-only zero/leakage bounds before and after,
actual terminal voltage and settled signed current; retain
overrange/invalid observations. Protect the instrument and DUT
under reviewed grounding and current-limiting conditions;
do not attach a meter to an unreviewed powered board.
Do not let a guard change the intended PCB leakage path and
then generalize that artificial measurement to an unguarded board.

Reproduce the interval arithmetic and independent nodal control:

```sh
pytest -q tests/test_a1_sense_current.py
```

A qualified bound must cover the actual environmental and
operating states. Neither an instrument resolution, a nominal
insulation-resistance check, nor a passing synthetic enclosure
closes the physical gate.

A [local POR guard feasibility review](target-a-a1-local-por-guard-review.md)
checks a listed glitch-free supervisor against its pull-up, threshold
and rail-slew limits. It does not release the arm or B window design.
