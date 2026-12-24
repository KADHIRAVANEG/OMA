# Target A optical closure: A0 hold and A1 design direction

**Status: component-level screening only; no qualified prototype or fabrication
release.** This applies to the 250-kbaud UART POF adapter, not the separate 32 Gb/s
matched-link study.

## Existing HFBR path

The [Broadcom HFBR datasheet, pp. 7, 10 and 12](https://docs.broadcom.com/doc/AV02-1501EN)
specifies HFBR-1521Z optical output of −16.5 to −7.6 dBm at **60 mA DC**, at
the end of a 0.5 m standard POF reference, over 0–70 °C. The matched HFBR-2521Z
receiver specifies −21.6 to −9.5 dBm under its stated supply, output-load and
alignment conditions. Do not count the reference cable or its coupling twice.

For 1 dB reserve at both ends, the bright transmitter requires at least
−7.6 − (−9.5) + 1 = **2.9 dB** of total loss *added after* that reference.
The weak transmitter permits at most −16.5 − (−21.6) − 1 = **4.1 dB**.
The candidate's 0.5 dB assumption puts the overload margin at −1.4 dB, or
−2.4 dB after reserve. The [generated calculation](../../photonics/link-budget/prototype-budget.json)
keeps this conditional window separate from design qualification. An
attenuator's nominal rating alone cannot close the window: the combined
added-loss interval, including path variation and uncertainty, must fit
inside it. The 1 m cable is not a measured 0.5 dB allowance.

That arithmetic also assumes the 60 mA optical row applies. The 51 Ω A0
screen gives approximately 41.6–78.4 mA using diode voltage extrema specified
at 60 mA, not guaranteed current or optical output over those corners.
Even under that screening approximation, obtaining at least 60 mA and
staying below the absolute 80 mA DC rating would require a 5%-tolerance
nominal resistor of at most 35.4 Ω and strictly greater than 50 Ω,
respectively. These incompatible limits rule out treating a resistor swap
as a qualification argument. Exactly 60 mA on a single unit would not
guarantee output across units, supply and temperature. If retaining the
HFBR pair, specify a controlled drive and establish qualified optical
extrema over its actual tolerance band, then bound the added loss.

## A1 candidate: lower-drive matched AFBR parts with a receive level interface

Broadcom's [upgrade guide, p. 15](https://docs.broadcom.com/doc/AV00-0269EN#page=15)
identifies AFBR-1521CZ and AFBR-2521CZ as same-footprint candidates but calls
for changes to both interfaces. [AFBR datasheet, pp. 9–11](https://docs.broadcom.com/doc/pub-005771)
gives −11 to −3 dBm Tx at **10 mA DC** and −24 to +1 dBm peak Rx at the
1 mm POF reference. At that test point there is 13 dB weak-edge and 4 dB
bright-edge headroom before reserve and added loss. By contrast, the
30 mA row permits +2 dBm Tx, brighter than the +1 dBm Rx maximum at the
reference. The 10 mA row is a design-screen anchor, not approval of a
particular 10 mA nominal driver or its dynamic behavior.

Evaluate a separately reviewed low-current driver around that point,
using the [Broadcom driver note](https://docs.broadcom.com/doc/pub-005893)
for polarity, edge shape and optical overshoot. Do not reuse the A0
51 Ω circuit. The AFBR receiver's guaranteed high is only 2.5 V, below
the [ATmega2560](https://www.microchip.com/en-us/product/ATMEGA2560)
ordinary-input 0.6 × VCC threshold (3.0 V at 5 V). Prefer a non-inverting
TTL-input, 5 V CMOS-output stage such as the
[TI SN74AHCT1G125](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf)
as a **candidate** (2.0 V minimum high and 0.8 V maximum low input
thresholds). Verify output levels at actual load, TX/RX polarity, idle
state, rail and reset sequencing, independently powered endpoint
behavior, and no back-power when either side is off. A passing static
screen cannot establish those properties or eliminate overshoot.

Before considering release, require an independently reviewed A1
schematic/layout, measured drive/pulse and receive-level envelopes,
bounded received optical rise/fall and bright/weak powers at the same
reference plane, rail/temperature/path coverage, and a qualified UART
trial. No A1 schematic, circuit validation, purchase or fabrication is
represented by this note. Leave A0 unchanged and blocked.

The next review artifact is the [A1 pin/net and power-state register](../architecture/target-a-a1-interface-review.md). Its explicit unresolved boundaries prevent it from being used as an approved schematic or fabrication package.
