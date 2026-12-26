# Target A A1 optical interface: pin/net review package

**Not for fabrication or assembly.** No hardware, signal-integrity or electrical
qualification has been performed. This is a separate A1 candidate; A0 remains
unchanged and blocked. The [editable connection register](../../hardware/prototype/a1/interface-review.json)
describes known component connections and explicitly unresolved boundaries.
Although KiCad 10 CLI is available, a completed native schematic would imply
resolved rail, enable and off-state isolation circuitry that is not yet designed.
This package instead supplies the source necessary for that next schematic review.

## Driver: exact 3.3 V reference topology, not a drop-in

[Broadcom pub-005893, Fig. 1 and p. 4](https://docs.broadcom.com/doc/pub-005893)
describes a 3.3 V XOR driver and example values based on typical behavior of a
small sample set. The register uses the SOIC-14 SN74LVC86AD; pin mapping is
cross-checked against [TI SCAS288R, pin table and §5.4](https://www.ti.com/lit/ds/symlink/sn74lvc86a.pdf).
U1 pins 1, 4, 10, 13 and 14 are at 3.3 V; pin 7 is signal ground. UART TX
enters pin 2. Pin 3 drives 5, 9, 12; outputs 6, 8, 11 are paralleled only in
this exact reference topology and lead to the LED cathode. The LED anode is
fed through R2 with a separate R3–C1 series branch from 3.3 V. Reference
values for the nominal 10 mA region at 25 °C are R2 145 Ω, R3 48 Ω and C1
187 pF (calculated for the target peak, not measured values). The application note separately reports a three-sample typical test with 130 Ω, 43 Ω and 180 pF at an approximately 11 mA target. Neither set guarantees the unpeaked candidate. Optional cathode pull-up R1 is 4.7 kΩ. R3 and C1 (and R1) remain
not populated in the conservative *review starting configuration*; this is
a proposed deviation from the application-note peaking setup, not a claim
it transmits correctly. Reintroducing peaking is a separate review decision
with current, timing and optical-overshoot evidence. Do not substitute a
different XOR IC or parallel arbitrary push-pull outputs.

| Input (valid operating rails) | U1 pin 3 | Cathode output | LED intention | RX TTL output |
|---|---|---|---|---|
| High (idle) | Low | High | Off | High |
| Low | High | Low | On | Low |

The receive-side noninverting buffer preserves this end-to-end UART polarity
once enabled. The table is Boolean intent only: off leakage, rail ramp,
receiver reset, pulse shape and post-reset behavior remain open.

**The 10 mA DC optical row is not a 5-Mbaud link guarantee.** The
[AFBR datasheet, p. 6](https://docs.broadcom.com/doc/pub-005771#page=6)
specifies a greater-than-20-mA forward peak condition for its AFBR-15x1CZ
guaranteed 5-Mbaud link. Target A instead aims at 250 kbaud and must be
qualified at that rate and in the chosen drive region. The 10 mA DC Tx
row is −11 to −3 dBm; the matching receiver's optical range is −24 to
+1 dBm under stated conditions, giving 13 dB weak and 4 dB bright margin
before added loss or reserves (pp. 9–11). Using 30 mA solely to meet the
higher-rate condition is not a solution: that DC row allows +2 dBm,
i.e. 1 dB above the receiver bright limit before additional loss.

With 3.135–3.465 V rail, a **screening assumption** of 0–0.55 V gate drop,
1% R2 tolerance and the data-sheet 1.4–2.3 V forward-voltage row, the
illustrative DC expression returns 1.95–14.38 mA, before any peaking.
The calculation's lower endpoint is outside the forward-voltage row's
specified 3–30 mA current range, so this is not a rigorous diode-load
bound. It demonstrates that these assumed corners cannot establish the
10 mA optical row at all conditions. Nor are the paralleled gate's dynamic
current split, cross-conduction and overshoot guaranteed by a static VOL
row. The allowed LED current/pulse duration limits, the XOR package/output
current limits and regulator current/transient envelope need review. At
250 kbaud a held-low UART level or a run of zero bits may be long, so
short-pulse-only ratings do not license that drive current.

The current firmware uses UBRR1=3, U2X1=0 and 8N1. At the nominal 16 MHz
Mega clock, [Microchip AVR306 Table 3-1](https://www.microchip.com/content/dam/mchp/documents/OTH/ApplicationNotes/ApplicationNotes/Atmel-1451-Using-the-AVR-USART-on-tinyAVR-and-megaAVR-devices_ApplicationNote_AVR306.pdf#page=5)
gives 250 kbaud (4 µs per bit). The following are ideal, gap-free repeated
byte controls for the intended light-on-low polarity, not measured optical
duty or an instruction to apply a peak current. Each byte includes a low
start, eight LSB-first data bits and a high stop.

| Repeated byte | Light-on share | Longest contiguous light-on interval |
|---|---:|---:|
| 0x00 | 90% | 36 µs |
| 0x55 | 50% | 4 µs |
| 0xFF | 10% | 4 µs |

A held-low fault has no stop-bit duration bound. The transmitter absolute
limit for peaking above 30 mA includes a 1 µs pulse-width ceiling and an
average current ceiling of 30 mA (Broadcom p. 8). None of the ideal
4 or 36 µs on intervals is a short-pulse exception. The receiver's
±30 ns pulse-width distortion row (p. 11, notes c-f) is conditional on
5-Mbaud PRBS-7 with 50% duty, specified optical edges, 5 kΩ / 20 pF test
load and ideal alignment with the listed source and POF. The 250-kbaud
unpeaked candidate and its different pattern/run lengths need their own
dynamic evidence. These screening controls do not qualify the link.


### Keep receiver timing prerequisites separate

The [AFBR data sheet, pp. 9 and 11](https://docs.broadcom.com/doc/pub-005771)
and [Broadcom component guide, p. 15](https://docs.broadcom.com/doc/AV00-0269EN)
distinguish these quantities. Preserve each test condition rather than
assigning all three timing figures to a common end-to-end UART budget.

| Source quantity | Boundary | Required conditions or interpretation |
|---|---:|---|
| POF peak input range | -24 to +1 dBm | Specified POF measurement plane |
| Receiver pulse-width distortion | +/-30 ns | Notes c-f: load, source/alignment, 5 Mbaud PRBS-7 at 50% duty, optical input edges at most 20 ns (10-90% rise and 90-10% fall), 50% amplitude crossings |
| Receiver propagation delay | 60 ns max | Notes c,d: specified load and optical source/alignment |
| Receiver propagation skew | 20 ns max | Notes c,d,g: part-to-part variation under matched signal/environment, peak input at least -21 dBm |

The -21 dBm condition applies to skew, not the other two timing rows.
It does not bound unequal-power paths, edge asymmetry in one receiver,
or synchronization between two independently clocked endpoints.
For example, take the 10 mA DC transmitter range [-11, -3] dBm at the
0.5 m POF reference, assume comparable optical reference planes, and
subtract a nonnegative added attenuation A in dB. The received interval
is [-11-A, -3-A] dBm. The scalar range permits A up to 13 dB, without
additional guard band; the separate skew power prerequisite permits
only A up to 10 dB. At A = 11 dB, [-22, -14] lies inside the scalar
range but does not guarantee the skew power prerequisite. These are
conditional DC calculations, not route allowances for an assembled
link or proof that any timing row applies at the actual UART waveform.

The transmitter rise/fall specification uses 20-80% and 80-20%
crossings, with a max of 30 ns for its specified Figure 10 drive at
30 mA and 5 V. That cannot establish the receiver PWD test's
10-90%/90-10% limit at its receiving plane. To see why, consider two
invented monotonic rising edges:

| Edge | 10% crossing (ns) | 20% | 80% | 90% | 20-80% span (ns) | 10-90% span (ns) |
|---|---:|---:|---:|---:|---:|---:|
| A | 0 | 4 | 16 | 20 | 12 | 20 |
| B | 0 | 10 | 22 | 40 | 12 | 40 |

Both have the same inner span; only A satisfies the outer-span limit.
This is a synthetic crossing control, not a captured optical edge.
[Broadcom's 3.3 V driver note, p. 6](https://docs.broadcom.com/doc/pub-005893)
shows typical 4.5 ns rise and fall and 3.1 ns TX distortion at 25 C
with its peaking circuit, target 11 mA peak and 5 Mbaud PRBS.
Its small sample and circuit-specific tests do not establish worst-case
A1 behavior. A separate [link application note, pp. 6 and 8](https://docs.broadcom.com/doc/AFBR-15x1CZ-AFBR-25x1CZ-AN)
reports pulse-width distortion under an ON/OFF pattern, duty-cycle
distortion under PRBS, and average electrical-to-electrical delay
including the POF transit for three typical links; those metrics are
not interchangeable with the receiver-only bounds.

For a future authorized waveform record, separately identify the
receiving optical reference plane, extrema, percentage crossings,
pattern and preceding idle, supply/loading, part and direction. The
controller-level UART acceptance must use the actual electrical
thresholds and independent timebase at the operating framing rate,
not only an optical 50% crossing. Neither this review nor the
synthetic controls change the A0 overload failure or qualify A1.

## AFBR pin mapping and receiver interface

Use the component table in [Broadcom pub-005771, pp. 6–8](https://docs.broadcom.com/doc/pub-005771).
TX pin 1 is LED anode, 2 cathode; pins 3 and 4 connect to signal ground per
manufacturer recommendation. RX pin 1 is inverted TTL data, 2 signal
ground, 3 filtered 5 V, 4 signal ground per pin-table recommendation
(the drawn example leaves it unconnected). Housing pins 5 and 8 on both
parts are reserved for **local chassis ground** and must not be copied from
A0's isolated retention pin nets. Chassis-to-signal grounding, ESD,
footprint orientation and actual mechanical construction remain independent
review items. No conductive inter-endpoint chassis connection is proposed.

RX1 gets a 1 µH series supply filter with 10 µF before, and 10 µF plus 100 nF
after, as in the component application circuit (filter DCR, damping and
actual rail range to be selected). The intended receive buffer is
[TI SN74AHCT1G125DBVR, pin table and §§5.3–5.5](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf):
pin 1 active-low output enable, 2 input (RX TTL), 3 ground, 4 output to
the qualified RX boundary, 5 local 5 V; add 100 nF supply bypass. RX TTL
guaranteed low ≤0.4 V and high ≥2.5 V compare with AHCT input thresholds
≤0.8 V and ≥2.0 V, i.e. 0.4 V low and 0.5 V high static headroom at
the specified conditions. Direct RX-to-Mega high-level connection is
not qualified. The AHCT 4.5 V, 8 mA test row gives VOL ≤0.44 V and VOH
≥3.8 V, which is promising relative to ordinary-input thresholds on the
5 V AVR. Qualify actual load, rail and temperature rather than treating
this one row as a guaranteed loaded system result.

The [Arduino pinout](https://docs.arduino.cc/resources/pinouts/A000067-full-pinout.pdf)
identifies Mega UART1 D18/TX1 and D19/RX1; [Microchip DS40002211A §31.1](https://ww1.microchip.com/downloads/en/devicedoc/atmega640-1280-1281-2560-2561-datasheet-ds40002211a.pdf#page=355)
specifies 0.6 VCC minimum VIH for ordinary inputs in its 2.4–5.5 V supply
range. The powered 3.3 V XOR allows inputs up to 5.5 V, with 2.0 V VIH
and 0.8 V VIL (TI SCAS288R §5.4). The AVR 5 V heavy-load DC VOL row
at 20 mA is 0.9 V, not a blanket 0.8 V guarantee. The actual UART TX net
must meet the XOR low threshold including bias load, rail variation, and
connector/trace drop; add a reviewed level stage if this cannot be proved.

## Power and reset: deliberately not wired to external endpoints yet

This candidate assumes one authorized local 5 V domain per endpoint, not a
separate unqualified adapter 5 V source wired to a separately USB-powered
Mega. Derive a regulated 3.3 V domain from it using a regulator yet to be
chosen. Keep the RX filtered rail in its 4.75–5.25 V component range.
Neither the AVR 5 V rail nor the regulator's output may be assumed correct
without rail/load/dropout/transient evidence. Do not join two supplies on
the same output node. The two endpoints exchange data only by POF; do not
add a ground/power link between them, and do not assert isolation certification.

The register ends at two unconnected external data boundaries. R4 provides
a proposed UART TX idle bias after the local rails are valid; R5 keeps the
receive buffer disabled by default; R6 provides proposed MCU RX idle
bias when the buffer is disabled. All three are provisional 10 kΩ values
referenced to the local 5 V supply. Their loads and logic thresholds are
part of the next schematic review. A floating MCU TX must not cause LED
continuous drive; an invalid source/receiver state must not be interpreted
as evidence of UART operation. Use a proven rail supervisor and
default-disabled interface isolation, including during ramp-down and
when MCU is off but either board rail remains. In particular, R4 itself
can bias the XOR while 3.3 V is off even if the external TX boundary
is disconnected: the final design must isolate or gate that bias or
otherwise prove its power-off behavior. The XOR's 5.5 V input rating
applies to valid operating supplies, not evidence of power-off isolation.
The AHCT's powered high-Z output specification is not a demonstrated
Ioff guarantee at zero VCC. Do not assume the buffer enable makes
all partially powered combinations safe. Verify no injection/back-power
through either data or bias path. No live UART connect/disconnect is approved.

The [AFBR receiver data sheet, p. 11, footnotes a and h](https://docs.broadcom.com/doc/pub-005771#page=11)
lists POR release and assertion thresholds of 2.8 V and 2.6 V, respectively,
and 100 µs release delay, all **typical at 25 °C and 5 V**. Neither a
maximum release time nor guaranteed threshold corners are listed there;
p. 12 Fig. 13 illustrates typical behavior. Do not infer a receiver-ready
bound from those numbers or an arbitrary longer external delay, especially
for the alternate filtered 3.3 V rail. Keep RX disabled until supply
qualification, the separately established receiver-ready criterion and
application startup requirements hold. A guaranteed corner timing bound
or appropriate authorized bench evidence is still required.
An MCU reset can change pin direction; require defined idle, no
contention, no false startup frames and a fresh protocol epoch after
power or reset events. The rail supervisor, isolation parts, regulator,
actual connector and enable timing are explicitly unsolved in this file.

## Check the review register offline

```sh
python -B -S -P hardware/prototype/a1/check_review.py
pytest -q tests/test_a1_interface_review.py
```

The first command validates symbolic pin inventory and reference groups
and recomputes conditional arithmetic. It is not ERC, SPICE, waveform
simulation, native CAD, or a bench test. It cannot certify layout,
current sharing, an external connection, or actual power-off isolation.
Six review gates are deliberately open. Until schematic and power-state
review, do not create a manufacturing output from this register.

For a future authorized bench sequence, require: documented calibrated
rails and safe current limits first; drive current and transient edges
with steady-state and UART data-pattern corners; electrical receive
levels, reset and all-off/one-off states; received bright/weak optical
extrema at the declared reference plane with documented dynamic waveform
and path variation; then the paired 250-kbaud framed trial under an
explicit service criterion. Preserve raw evidence for each direction,
part/environment/path conditions and uncertainty. A successful link
trial does not establish 32 Gb/s feasibility.

The separate [A1 power-state candidate review](target-a-a1-power-state-review.md) compares local-source isolation, regulator reverse behavior and supervisor threshold tolerances. Its preferred split-rail boundary changes the receive conditioning stage and therefore is not yet wired in this register. Close the hardware enable and optical-drive gates before schematic release.
