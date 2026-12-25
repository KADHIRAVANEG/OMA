# Target A electrical and digital interface

Authoritative source: Arduino Mega 2560 Rev3 official pinout,
https://content.arduino.cc/assets/Pinout-Mega2560rev3_latest.pdf (page 1).
Selected purchased board: A000067; verify genuine board/revision before wiring.

| Adapter J2 | Net | Endpoint board header | Direction |
|---|---|---|---|
| 1 | TXD | D18 / TX1 / PD3 | Endpoint → adapter |
| 2 | RXD | D19 / RX1 / PD2 | Adapter → endpoint |
| 3 | GND | GND | Common reference within each endpoint/adapter pair |

Endpoint USB powers only the endpoint; adapter power is separate. Never connect
its 5-V output to the endpoint 5-V rail. Connect ground first; keep UART disconnected
until both sides are powered and stable. Hot-plug/back-power immunity is not designed.
250000 baud, 8N1, idle high. In SN75451B the AND output truth table is high/off when
both inputs are high; a tied-high enable gives LED-off for idle-high data. Illumination
pulls receiver output low, preserving the binary logic sense end-to-end. Verify on
scope before protocol tests. Receiver pin 4 is the internal pull-up terminal, not
its VCC pin: VCC is pin 3. Retaining pins 5/8 remain electrically unconnected.

Clock/reset/USB/ICSP use the purchased board's documented implementation. Programming
uses its normal bootloader or documented ICSP; no FPGA package pins are assigned.
A reset hold and 500-ms startup delay precede traffic. Prototype serial diagnostics
are electrical and local; only the payload crosses the optical links.


## Clock-only qualification screen (offline)

The nominal divider and the local time report are not independent references.
In [the endpoint firmware](../../firmware/src/mega2560.c), USART1 normal mode
uses UBRR1 = 3 (16 samples per bit, four CPU clocks per sample), and Timer0 CTC
uses prescaler 64 and OCR0A = 249. At a nominal 16 MHz:

- Optical UART: 16,000,000 / (16 * 4) = 250,000 symbols/s.
- Timer0 compare: 64 * (249 + 1) = 16,000 CPU clocks per reported ms.
- One nominal diagnostic ms thus spans exactly 250 optical symbols even
  when the oscillator is off-frequency. This ratio cannot calibrate either.

The [Arduino A000067 Rev3e schematic, sheet 1](https://docs.arduino.cc/resources/schematics/A000067-schematics.pdf)
identifies the main MCU resonator Y1 as CSTCE16M0V53-R0.
[Murata comparison DR-E17-0030A, 2019-05-29, section 1](https://www.murata.com/~/media/webrenewal/products/timingdevice/ceralock/nem/comparison/dr-e17-0030.ashx?la=en)
lists initial tolerance 0.5%, temperature shift 0.3% (-20 to 80 C),
and aging 0.2% from the starting value. Adding the magnitudes on the
nominal-frequency basis gives an illustrative +/-1.00% bound on each
endpoint, not a measured board oscillator specification. The temperature
and aging shifts are stated relative to the initial value; allowing the
product of the initial and combined shift bounds, a rounded illustrative
+/-1.003% envelope also covers that arithmetic interpretation. These are
component-level screens only: verify fitted resonator, supply, environmental
conditions, assembly, aging conditions and the complete oscillator behavior.
The high-frequency corner is not an assertion that the MCU has been qualified
above its specified operating frequency.

Let f = 16 MHz * (1 + e), with independent transmitter and receiver errors
eT and eR bounded by +/-b. The receiver's incoming-to-local baud ratio is
(1 + eT)/(1 + eR). Its extremes occur at opposite clock corners, not at
equal clock errors. The table is calculated, not observed.

| Conditional quantity | b = 1.00% | b = 1.003% |
|---|---:|---:|
| Individual baud range (symbols/s) | 247500 to 252500 | 247492.5 to 252507.5 |
| Minimum incoming/local ratio | 0.980198 | 0.980139 |
| Maximum incoming/local ratio | 1.020202 | 1.020263 |
| True seconds per 600000 uninterrupted local ticks, fast clock | 594.059406 | 594.041761 |
| True seconds per 600000 uninterrupted local ticks, slow clock | 606.060606 | 606.078972 |

[Microchip DS40002211A, section 22.8.3, Table 22-2, p. 215](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf#page=215)
provides the normal-speed 8-data-bit, no-parity receive ratio range:
Rslow = 144/151 (95.36%) and Rfast = 160/153 (104.58%). The tabulated
slow-side total error does not agree exactly with the ratio column; use
the equations, not that inconsistent rounded error entry. The recommendation
of +/-2% receiver error assumes an allocation between transmitter and
receiver; it is not a +/-2% limit on their combined ratio. Both illustrative
clock envelopes are inside the ratio range. This is an ideal sampling
screen, not evidence of an adequate optical waveform, actual device
timing, or qualified physical operation.

For a fixed local count N of correctly serviced timer compare events,
elapsed true seconds = N / (1000 * (1 + e)). If a goodput numerator B is
independently qualified and refers to those same events, B / (N/1000)
divided by true goodput is 1/(1+e). At +/-1% it is 0.990099 to 1.010101.
Two endpoints may simultaneously report exactly the nominal local
symbols-per-ms ratio and have different true durations and baud rates.
The example assumes no lost timer compares, wrap ambiguity, or mismatched
counter windows. It is not a measurement of actual clock drift.

Reproduce the arithmetic using exact rational values (Python standard
library only):

```python
from fractions import Fraction as F

for b in (F(1, 100), F(1003, 100000)):
    lo, hi = 1 - b, 1 + b
    assert F(144, 151) < lo / hi < hi / lo < F(160, 153)
    print("baud", float(250000 * lo), float(250000 * hi))
    print("incoming/local", float(lo / hi), float(hi / lo))
    print("true seconds", float(600 / hi), float(600 / lo))
    print("reported/true goodput", float(1 / hi), float(1 / lo))
```

The physical clock and waveform gates remain open. When equipment is
available, record each endpoint's actual TX period against the same
independent calibrated reference, both directions, and qualify the
receiver threshold crossings and pulse widths separately. Long runs
(0x00/0xff), alternating bits (0x55), and successive bytes distinguish
constant propagation delay from unequal edge delays and timing
distortion. Reconcile the endpoint counter epochs and compare elapsed
local ticks to the independent reference before reporting bit/s.
USART0's USB console uses double-speed mode and UBRR0 = 16; its
nominal 117647 symbols/s is relative to the requested 115200 host setting,
not the measured incoming/local ratio at the USB bridge. Qualify it
separately. No baud, protocol, hardware, or firmware change follows from this screen,
and no physical capture has been made.
