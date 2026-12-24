# Target A: optical on/off qualification and detector chain

**Bench method candidate, not measured or released.** No fixture, meter,
scope, transceiver or laboratory is presently available for validation.
Do not connect an unreviewed board or obtain a hardware result from the
illustrative arithmetic below. This note complements the A1 current,
rail and optical-drive review, not the higher-rate matched-link study.

## Preserve the component and optical reference plane

| Candidate | On-state optical acceptance | Off-state evidence |
|---|---|---|
| A0, HFBR-1521Z / HFBR-2521Z | Receiver logic-zero row -21.6 to -9.5 dBm; with the existing 1 dB reserve, the guarded interval is -20.6 to -10.5 dBm (8.71 to 89.13 uW) | Receiver logic-one row specifies -43 dBm maximum under its stated electrical conditions |
| A1, AFBR-1521CZ / AFBR-2521CZ | POF peak input row -24 to +1 dBm (3.98 to 1258.93 uW); separate 250-kbaud acceptance and reserve remain to be established | The POF off-state row puts -40 dBm in the **minimum** column; do not silently reinterpret it as a guaranteed maximum off-state limit |

Sources: [Broadcom AV02-1501EN pp.7, 12](https://docs.broadcom.com/doc/AV02-1501EN#page=12)
and [Broadcom pub-005771 pp.9, 11](https://docs.broadcom.com/doc/pub-005771#page=11).
The older A0 row is at 0-70 C, 4.75-5.25 V and stated low-output
test current; its 25 C bright limit is a different row. Neither
the 60 mA drive specification nor the 5-Mbaud timing claims transfer
to the redesigned drive. A1's datasheet reference uses a large-area
detector at the end of a 0.5 m, 1 mm, NA 0.5 POF. Preserve the actual
receiver input plane during measurements of the intended 1 m assembly,
and separately reproduce the reference plane for a datasheet comparison.
Do not double-subtract connector/fiber loss or use a PCS/MMF adapter
calibration for POF without checking the coupling.

For A1 obtain clarification of the off-state row or establish an
explicit conservative design criterion and qualify the receiver's
actual electrical high/idle behavior at the selected conditions.
A labeled optical off-state target is not a guaranteed vendor threshold.
The off-state measurement must have enough sensitivity to establish
an upper bound, not just display zero or a below-range indication.
For A0, -43 dBm is only 50.12 nW; the 50 nW lower measurement
range of a candidate [S120C Si sensor (archived manufacturer table)](https://www.thorlabs.com/catalogpages/Obsolete/2021/CAL-S132.pdf#page=10)
by itself leaves essentially no margin to bound this limit. Check the
actual head serial number, calibration, coupling and uncertainty.

## Why meter bandwidth and measurement mode matter

An optical meter returning a time average is useful for a stable
calibration source, not sufficient to demonstrate peak/on-state power
or residual off light during UART traffic. The ideal light-on share
of repeated 0x00 / 0x55 / 0xFF at 250 kbaud 8N1 is 90/50/10 percent
(see the [interface review](../architecture/target-a-a1-interface-review.md)).
At ideal 50% duty, zero off light and -8.5 dBm on-state, the average
would be -11.51 dBm; the average appears inside A0's guarded window
though the on-state exceeds its bright limit by 2 dB. Multiplying
an arbitrary average by two does not establish peak power when duty,
rise/fall, burst structure or residual light are unknown.

A concrete borrowed-meter screen is the Thorlabs PM100D plus individually
calibrated compatible Si sensor. Its [manual §§3.2.4.1.1, 7.3](https://media.thorlabs.com/globalassets/items/p/pm/pm1/pm100d/17654-d02.pdf#page=24)
describes low bandwidth for CW/average and high for peaks, with range-
dependent analog bandwidth at most 100 kHz. The current-range table
gives just 10 kHz on the 500 nA range and 1 kHz on the 50 nA range.
Even the advertised maximum is not a verified 4-us pulse measurement.
For illustration only, a unity-gain single-pole 100-kHz response to
periodic 4-us on / 4-us off has r = exp(-2*pi*100000*4e-6) = 0.0810;
steady peak = 1/(1+r) = 0.9251 and trough = r/(1+r) = 0.0749
of the true on level. That is -0.338 dB peak error and nonzero apparent
off light despite an ideal zero-off source. The meter's actual
response need not be single-pole; never use this as a correction.
A slow, traceably calibrated meter remains useful for DC transfer,
provided the range, spectrum and coupling are qualified.

## Candidate separate waveform channel

A large-area Si amplified detector with DC coupling, suitable analog
bandwidth and an oscilloscope is a candidate bench instrument, not
a requirement to purchase a specific part. For example, the
[manufacturer's archived PDA36A2 technical table, 0/10 dB settings](https://www.thorlabs.com/catalogpages/Obsolete/2023/PDA015A.pdf#page=3)
and [detector overview](https://www.thorlabs.com/catalogpages/obsolete/2019/PDA8A.pdf#page=12)
describe 13 mm2 (3.6 x 3.6 mm) area, 350-1100 nm response, at 0 dB
a 750 V/A gain into 50 ohms and 12 MHz bandwidth, 258 uV RMS noise
and up to 12 mV offset. 10 dB changes gain to 2380 V/A, bandwidth
to 1.6 MHz and listed noise to 192 uV RMS. Higher gain trades speed
for sensitivity. The 0-5 V output range is for 50 ohm loading, not
the 0-10 V Hi-Z configuration; use the exact manual for any actual
instrument found in the lab. Archived specs are an engineering example,
not a current availability or calibration claim.

For scale only, assuming 0.4 A/W effective responsivity, 0 dB and 50 ohm
gives 300 V/W. The following ideal dark-subtracted amplitudes are
not measured detector levels; effective responsivity at the actual
spectrum remains unknown.

| Optical level | Ideal power | Illustrative 0 dB signal |
|---|---:|---:|
| A0 guarded lower -20.6 dBm | 8.71 uW | 2.61 mV |
| A0 guarded upper -10.5 dBm | 89.13 uW | 26.74 mV |
| A1 POF peak lower -24 dBm | 3.98 uW | 1.19 mV |
| A1 POF peak upper +1 dBm | 1258.93 uW | 377.68 mV |
| A0 off maximum -43 dBm | 50.12 nW | 15.04 uV |
| A1 off row -40 dBm (minimum column) | 100 nW | 30.00 uV |

At the illustrative 0 dB setting, the weak on-state amplitude can be
only millivolts and the off-state amplitude is well below the listed
RMS noise even before offset and drift. An observed low voltage at
that setting cannot prove a nanowatt-scale upper bound. Plan a separate
calibrated higher-sensitivity DC dark/off range and a fast waveform
range with overlapping reference powers; verify clipping, recovery
after bright pulses, linearity and bandwidth. A nominal bandwidth
12 MHz suggests a ~29 ns rise time *if* the response is approximately
single-pole (0.35/BW), not guaranteed transient fidelity. Include scope
input/filter/cable response and actual rise/fall verification at
the shortest relevant edge. Do not transfer DC calibration alone to
nanosecond overshoot or infer optical off leakage from a saturated
fast detector.

Ensure the detector collects the required optical cone without
clipping. For a centered 1 mm core and a simple NA=0.5 cone in air,
a geometrical diameter screen is 1 + 2g*tan(asin(0.5)) mm for gap
g in mm; even a 3.6 mm square area gives only about 2.25 mm centered
ideal gap before a cone touches an edge. This ignores aperture,
tilt, modal distribution, housing, non-uniformity and reflection.
Use a closed light-tight fixture with repeatable mechanical datums
and position/angle/reseat checks; never infer calibrated coupling
from the size calculation. NIST's [spectral and spatial responsivity
description](https://www.nist.gov/programs-projects/spectral-responsivity-measurements-and-spatial-spectral-power-responsivity)
explains the dependence on wavelength and location; its
[calibration FAQ](https://www.nist.gov/pml/sensor-science/optical-radiation/faqs-spectral-responsivity-calibrations)
also distinguishes traceability of a result from a label on the meter.

## DC transfer and bounded acceptance

Use a calibrated meter/sensor with spectral response for the actual red
POF output and fixture. The AFBR transmitter peak-emission range is
630-685 nm, nominal 650 nm and typical 20 nm spectral FWHM (Broadcom p.9);
a nominal 660 nm menu setting is not itself sufficient. If S(lambda) is
the spectral power density at the measurement plane and R(lambda) the
sensor responsivity, the effective response is integral(S*R)/integral(S).
A meter dividing the photocurrent by R(660 nm) instead reports that
ratio of responses times the actual total power. Measure or defensibly
bound the spectrum and response including spectral tails; a peak
wavelength range or FWHM is not a support bound. NIST's [optical fiber
power measurement report](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=706)
describes spectral responsivity, linearity and fiber/connector
configuration as separate characterization issues.

For an authorized supervised bench, substitute the calibrated meter
and fast detector at the identical reference plane, retaining the
fixture positions. Use a stable independent light level at several
powers spanning the expected range and repeated before/after meter
readings to bound drift/reseat effects. Retain obscured-input baseline
voltage for each gain/termination. Derive a dark-subtracted transfer
slope in V/W, verify it with independent held-out levels rather
than forcing the intercept to zero, and retain a separate estimate
for nonlinearity, spectral/coupling mismatch and dynamic bandwidth.
If none can be bounded, do not qualify the dynamic optical window.
Do not average readings in dBm or subtract baseline in dBm: work in
linear optical power and voltage.

Illustrative rectangular interval example, with **invented** numbers:
a DC transfer level [19.6, 20.4] uW and dark-subtracted voltage
[5.7, 6.3] mV imply a conditional slope interval [279.41, 321.43] V/W.
Only if a linear transfer and the additional uncertainty contributions
have independently been bounded for the actual waveform can that
interval propagate. For a dim on-state [2.55, 2.75] mV and bright
peak [25, 27] mV, the dim lower bound is 2.55 mV / 321.43 = 7.93 uW
(-21.01 dBm) and bright upper bound 27 mV / 279.41 = 96.63 uW
(-10.15 dBm). Midpoint estimates using 300 V/W are 8.83 and 86.67 uW
(-20.54 and -10.62 dBm), both inside A0's guarded interval;
the conservative interval fails both reserve edges. Do not call
the rectangular envelope a statistical confidence interval. Real
uncertainties may be larger and correlated; no gain/noise/range
or calibration has been measured for OMA.

## Operator acceptance record (each direction separately)

1. Record the exact TX/RX revision, fiber, reference plane and alignment,
   actual supply/drive current, ambient and enclosure/interlock; no
   testing until reviewed electrical and optical safety gates permit.
2. Record meter/head serial and calibration interval, wavelength/response,
   selected range and power units, detector model and actual gain,
   load, scope input bandwidth, sampling, reference trigger and
   calibration/held-out transfer data. Preserve raw files and uncertainty.
3. Verify dark, continuous on (only when permitted by reviewed current
   limits), and pattern-dependent pulse extrema. Measure 0x00/0x55/0xFF
   and diagnostic frames, relative timing to electrical TX/RX, residual
   off-state level and coverage of actual transients. Retain saturation,
   overrange, below-range and missing-sample flags; no interpolation
   over an unobserved bright maximum.
4. Apply the correct revision-specific on-state lower/upper bounds to
   each direction with uncertainty and reserve. A0 remains analytically
   blocked; A1 reserve and off-state criteria need explicit review.
   Withhold any result if dynamic/weak/bright/off coverage is missing,
   if a detector clips or cannot resolve the off level, or if the setup
   is not traceably calibrated for the selected spectrum and coupling.
5. Only a separately reviewed electrical/optical result can precede
   the [directional payload trial](target-a-directional-exposure.md).
   None of this substitutes for actual 250-kbaud framed service,
   paired receiver error evidence, or the distinct matched-link energy study.
