# Target A A1: power-state and rail candidate review

**Not a wiring release or a validated electrical design.** This note is a
separate follow-up to the A1 interface register, not a change to that register.
No schematic, board, hardware measurements, purchase or fabrication is approved.
The optical current and dynamic link gates remain open. In particular the AFBR
10 mA static optical row does not qualify 250-kbaud operation and its 5-Mbaud
link guarantee has a greater-than-20-mA peak condition.

## Decision

| Candidate | Useful evidence | Outstanding obstacle |
|---|---|---|
| One shared 5 V source and existing AHCT path | Fewer power domains | Actual MCU rail source, connector/off-state paths, AHCT output Ioff and XOR unpowered input behavior not established |
| Keep separate MCU and adapter 5 V sources, direct A0-style UART wires | Minimal parts | Reject: partial power and cross-bias paths are not proven blocked |
| Separate local sources, fixed-direction dual-rail TXU0202, AFBR RX at filtered 3.3 V and TTL conditioning at that same RX rail | Component-level Ioff and rail-disconnect behavior, correctly directed signals, no direct cross-supply bias | **Preferred for the next schematic review**, still needs enable/reset, regulator shutdown, load and analog rail-state validation |

The MCU's actual 5 V rail is domain A; the separately sourced adapter 5 V rail
feeds a local 3.3 V domain B. Do not join the two 5 V supplies. Their signal
returns are shared **within one local endpoint**; opposite endpoints are
connected by POF, with no proposed electrical return between them. This does
not establish safety-rated isolation. The TXU A-port supply comes from the MCU's
actual rail, not the adapter supply or a nominal VBUS. The MCU-off state must
be real at this pin. Regulator headroom and power metering scope must be
checked against the actual local sources. No connector pin assignment beyond
documented Mega D18/TX1 and D19/RX1 is implied.

## Specific 3.3 V rail candidates

A preferred initial review component is the fixed **LT1763IS8-3.3#PBF**, 500 mA,
reverse-protected [ADI LT1763 data sheet, pp. 2–5, 13–14, 18](https://www.analog.com/media/en/technical-documentation/data-sheets/1763fh.pdf).
Its full-range 3.22–3.38 V output limits at input greater than 4.3 V and load
greater than 1 mA (up to 500 mA, subject to junction-temperature limits)
fit the AFBR nominal 3.3 V ±5% range before filter drop and transients.
A 4.75 V minimum adapter input leaves 0.45 V above the 4.3 V condition;
this is an input-headroom check, not evidence that the adapter supply
meets the requirement. Do not infer actual consumption from the 500 mA rating.

S8 fixed-output pin constraints: IN pin 8 receives adapter input; OUT pin 1
and SENSE pin 2 belong to the unfiltered 3.3 V node, sensed at the point
of regulation; pins 3, 6 and 7 are local signal ground. Pin 5 SHDN requires
a local defined enable or is tied to VIN for an always-on reference;
the latter does not implement the desired sequenced shutdown. Pin 4 BYP
may be unconnected initially, as the vendor allows. Use the vendor input
and output capacitor requirements: 1–10 µF input is a documented starting
range, output effective capacitance at least 3.3 µF (validate ESR and
stability for actual capacitor type, bias, temperature and filter network).
The output sense must not be relocated behind the receiver supply filter
without a new stability and TX-rail review.

LT1763 has reverse output protection; at nominal 3.3 V, forced output
with grounded input, p. 5 and Note 10 show 10 µA typical / 20 µA maximum
reverse **output** current at 25 °C into the output and out ground.
That is not a maximum for every voltage, temperature or ramp, nor a
whole-adapter leakage result. Its shutdown is not a guaranteed active
discharge function. Provide an explicit local bleeder at both the unfiltered
3.3 V node and the filtered receiver node. For a preliminary *isolated
lumped RC* calculation only, 2.2 kΩ ±1% from B to ground ensures at least
3.22 / 2222 = 1.449 mA steady load and dissipates at most 3.38² / 2178 =
5.25 mW over the specified output interval. If the effective capacitance
were bounded above by a **proposed** 40 µF and no source or coupling
feeds the node, 2222 Ω × 40 µF × ln(3.38 / 0.1) = 0.313 s to 0.1 V.
The actual receiver LC network, capacitance, residual charge, other
leakage and ramp need verification. Use a second bleeder across the
filtered node for local discharge, not a claim that the RC result bounds
the coupled LC system. Never treat a rail as off simply after a timer.

Alternative **TPS7A2033PDBVR**, [TI TPS7A20 SBVS338H](https://www.ti.com/lit/ds/symlink/tps7a20.pdf),
offers 3.3 V ±1.5% for the specified DBV 1–300 mA, VIN≥VOUT(nom)+0.3 V
conditions, giving 3.2505–3.3495 V. Its tighter accuracy is attractive
for the rail window below. The P suffix enables internal active output
discharge when disabled. However §6.3.7 explicitly warns against relying
on that discharge after input collapse with stored output energy, and
limits short-duration reverse current to 5% of rated current (15 mA
for the 300 mA part). This remains an alternate pending a defensible
reverse-path protection design. An [LM66100DCKR](https://www.ti.com/lit/ds/symlink/lm66100.pdf)
can screen a reverse-blocked upstream input path, with IN 1, GND 2,
CE 3 tied to VOUT 6 for the intended comparison, NC 4 and unused ST 5
treated per pin table. It does not on its own protect the LDO's internal
reverse path, and its on-resistance, comparator threshold, input collapse
behavior and transient charge must be included. Do not select an LDO solely
from its dropout headline or replace A0's regulator based on this note.

## Candidate digital boundary

[TI TXU0202DCUR, SCES942A §§6–7, 9](https://www.ti.com/lit/ds/symlink/txu0202.pdf)
has separate A/B supplies and fixed bidirectional channel directions.

| TXU0202DCU pin | Candidate connection |
|---|---|
| 1 B2 | Conditioned RX in B-side logic |
| 2 GND | Local signal return |
| 3 VCCA | Actual MCU 5 V rail |
| 4 A2Y | MCU D19/RX1 |
| 5 A1 | MCU D18/TX1 |
| 6 OE | Active-high, hardware-qualified enable, normally held low |
| 7 VCCB | Unfiltered B 3.3 V |
| 8 B1Y | Existing A1 XOR input U1.2, with B-only idle-high bias |

Both supplies have local decoupling per TI. This is a noninverting
translator. It specifies Ioff and high-impedance outputs when either VCC
is less than 100 mV or disconnected while the other is within its
operating range; the device also documents sequenced power behavior.
The undefined **0.1–1.1 V intermediate region** cannot simply be
classified as off or operating by applying the <100 mV claim.
Keep OE low during rail transitions, with a default pulldown; release
requires the hardware qualification below. The whole adapter can have
other leakage paths. Do not conflate part Ioff with zero current or
certified enclosure isolation.

TXU input nodes have weak integrated pulldowns. Bias A1 from MCU's own
rail before enabling translation, if needed to define TX reset idle.
Bias B1Y/XOR input up only to B3.3 V when high impedance; the existing
A1 5 V TX bias is **not** to be retained in this alternate.
Bias D19/RX1 only to the actual MCU A rail. The bias resistors and trace
loads must be selected against all-state output leakage, output-drive,
input threshold and rise/fall requirements; 10 kΩ bias alone does not
prove the TXU 0.1 mA output-level test row applies. If the MCU is off,
neither remote bias may inject into the MCU or B rail. When the active
MCU and adapter power rails are valid, the B-side idle high means the
reference XOR/LED logic intends light off. For intentional power-down,
follow the TXU input-low-before-supply-disconnect recommendation while
OE is *already disabled*, retaining the separate downstream idle bias.
An unexpected brownout requires independent testing.

AFBR-2521CZ permits 3.3 V ±5% as well as 5 V
([Broadcom pub-005771, pp. 7–11](https://docs.broadcom.com/doc/pub-005771)).
Prefer its filtered 3.3 V supply in this alternate. Preserve the existing
candidate 1 µH supply filter topology but requalify its voltage drop,
damping and component values. A mere supply change does not elevate its
guaranteed TTL 2.5 V high to a full-rail CMOS high. TXU's Schmitt input
threshold table lists discrete 3.0 V and 4.5 V test rows; it does not
give a 3.465 V max-corner threshold in that table. Do not interpolate
a guaranteed direct-RX logic pass.

Instead screen a non-inverting **SN74LVC1G125DBVR**, [TI datasheet
§§4–5](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf), supplied
from the actual filtered RX 3.3 V rail. Pins: 1 OE active-low, 2 AFBR RX
data, 3 local GND, 4 TXU B2, 5 filtered RX supply. Its input logic
limits from 3.0 to 3.6 V are VIH ≥2.0 and VIL ≤0.8 V, compatible at
static reference conditions with the AFBR's 2.5/0.4 V TTL limits
(0.5/0.4 V margins). It has a specified Ioff test condition at VCC=0.
Its near-rail output at the low-load reference is a stronger candidate
input for TXU B2. Still check actual mixed-supply Schmitt thresholds
over all valid voltage/temperature corners, RX conditioner output load,
enable and off-state leakage. Enabling this buffer is not automatic;
its active-low control must be reviewed separately with fail-safe local
bias. Replacing the AHCT stage changes the register and is not a
drop-in wiring authorization.

## Window and enable review

Use [TI TPS3703 SBVS249B](https://www.ti.com/lit/ds/symlink/tps3703.pdf)
window supervisors as a concrete next candidate, not an already wired
rail-good circuit. The orderable **TPS3703A4330DSER** provides a nominal
±4% window around 3.3 V, ±0.7% threshold accuracy and 0.3–0.8%
hysteresis (pp. 5–8 and orderable addendum). With independent worst
endpoints, its assert window edges and conservative recovery interval are:

- Low threshold worst minimum: 3.3 × 0.96 × 0.993 = 3.145824 V.
- High threshold worst maximum: 3.3 × 1.04 × 1.007 = 3.456024 V.
- Re-entry worst low/high: 3.3 × 0.96 × 1.007 × 1.008 =
  3.215697 V; 3.3 × 1.04 × 0.993 × 0.992 = 3.380712 V.

The assert limits are within the AFBR 3.135–3.465 V rail range.
Re-entry margins against the LT1763 full-range static endpoints are
only about **4.3 mV and 0.7 mV**; filter effects and dynamic droop make
these insufficient as a system qualification. The tighter TPS7A20
would add static margin if its reverse-current gate were solved.
A supervisor is not a rail clamp and will miss some transients.

For the actual MCU 5 V rail, a nominal ±5% TPS3703A5500 threshold plus
±0.7% threshold tolerance is too wide to enforce a 4.75–5.25 V policy.
A candidate **TPS3703A3250DSER** (2.5 V, ±3% window) with a reviewed
1:1 SENSE divider might create narrower thresholds, but must account for
the actual divider error and SENSE bias current at operating corners
before declaring a 5 V acceptance interval. Its SENSE current table is
specified at 5 V, not a complete divider error model at 2.5 V.
The threshold variants and CT timing in the orderable table are explicit;
do not construct a nonexistent ordering suffix from general family options.

Independent supervisor checks are required on MCU A5, B3.3 and the
filtered AFBR supply. TPS3703 DSE pin mapping: 1 SENSE to its
monitored node/divider, 2 VDD, 3 CT, 4 RESET open-drain active low,
5 GND, 6 MR. A-version CT open has a specified 7–13 ms external
reset delay. The receiver's [POR specification, p. 11, notes a and h](https://docs.broadcom.com/doc/pub-005771#page=11)
lists 100 µs release delay and 2.8 V / 2.6 V release / assertion thresholds
as **typical at 25 °C and 5 V**, without minimum/maximum limits in
those rows. The external delay is not a worst-case receiver-ready
guarantee; qualifying the receiver's actual rail, readiness criterion
and release timing over the chosen conditions remains open.
Monitor the filtered receiver supply itself; monitoring B before L1
does not establish when the receiver rail qualifies. Prefer separately powered monitors
or a proven monitored-supply-independent arrangement. Do not wire-OR
open-drain reset lines with a live pull-up when one monitor may be
unpowered: TI specifies RESET undefined below the monitor's VPOR
(§8.4), and independent SENSE absolute ratings are not power-off
leakage guarantees. TPS386000 was considered but its recommended
(V_{SENSE}) must not exceed its own VDD, making independently
retained rails problematic without protection.

The desired OE function is **MCU valid AND B valid AND RX valid AND
authorized trial arm**, released only after POR and valid-state delay.
A [SN74LVC1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf)
three-input AND plus a separate arm gate is a plausible logic component
with Ioff; the analog interfaces to its inputs and the low-voltage
default state remain unqualified. Each good signal must become
provably low if its own source loses power, without borrowing the
opposite source's pull-up or backfeeding the monitor. A reset output
being low while powered is not proof it holds low when unpowered.
This is the unresolved enable gate, not an invitation to implement
the Boolean drawing and assume fail-safe behavior. Provide a
separate deliberate arm input held inactive by hardware during ramp,
reset, disconnect and fault. Firmware alone must not be trusted
before power/clock/reset qualification.

| Actual MCU A | Actual Adapter B / filtered RX | Required response (not tested) |
|---|---|---|
| Off (<0.1 V) | Valid | TXU disabled; B-side TX bias gives idle-high; no current into MCU beyond verified leakage budget |
| Valid | Off (<0.1 V) | TXU disabled; A-side RX bias gives idle-high; verify no current into dead adapter domain |
| Valid | B valid, RX not yet valid | Keep OE disabled and receiver conditioner in safe state; restart POR delay when filtered rail qualifies |
| Either invalid intermediate | Any | Keep trial unarmed; prove OE and LED behavior through ramps, not just fully off endpoints |
| Both valid and filtered RX qualified, not armed | - | Disable translation, keep local idle states |
| All qualified and armed | - | Validated translation only; protocol trial starts in new epoch |
| Power/reset fault within trial | Any | Disable, invalidate trial continuity, requalify and restart |

Before converting to a native schematic, independently close the exact
supervisor/arm/hardware inhibit and reverse-charge path: verify minimum
and maximum static levels, rail-window threshold tolerances, discharge
and UVLO with real coupled loads, power-off currents in both directions,
all power-up/down orders and intermediate voltages, RX filter POR,
idle drive, reset and data synchronization. The LED-current envelope,
optical peak and off-state limits, and 250-kbaud service criterion
need separate qualification. No known component or arithmetic result
in this note establishes a released design.

A separate [LED branch inhibit alternate](target-a-a1-led-inhibit-review.md) examines a noninverting open-drain sink, separately switched anode feed and an intact-series-resistor current ceiling. It remains a review candidate, with the arm and physical gates open.

A [reverse-protected regulator and damped receiver-filter alternate](target-a-a1-regulator-filter-review.md)
compares the fixed ADP7102 with the LT1763 under a proposed passive filter
envelope. This is conditional circuit analysis; the arm and hardware gates
remain open.
