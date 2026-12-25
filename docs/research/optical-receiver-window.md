# Two-sided optical receiver window

The matched-link benchmark checks an available loss allowance; it does not
model overload. This separate scalar sensitivity check asks whether a passive
optical path is **both** strong enough at the weak corner and weak enough at
the bright corner. It does not amend the original 20-case results or qualify
the OMA hardware. A receiver with a maximum permitted input can make a short
route infeasible. A [Cisco Gigabit SFP data sheet](https://www.cisco.com/c/en_in/products/collateral/interfaces-modules/gigabit-ethernet-gbic-sfp-modules/product_data_sheet0900aecd8033f885.pdf#page=2)
provides a product-specific example; no parameters from that module are used
in the synthetic case, and its guidance does not transfer to this design.

## Freeze the reference boundaries

For the launch, passive path, and receiver limits, give a common power metric,
wavelength band, service profile, environment range, and launch/receive
reference planes. Point your source labels at the actual evidence. Do not
equate average optical power and optical modulation amplitude merely because
both are in dBm. The profile should identify lane rate, waveform and error
criterion. Include temperature and other relevant operating conditions.
Matching labels attest a consistent declaration, not the truth of its source.

Use passive insertion loss in dB and launch/receive bounds in dBm at those
planes. For minimum received power, subtract the highest loss from the weakest
launch; for the maximum, subtract the lowest loss from the brightest launch.
The worst weak margin is weakest receive minus highest sensitivity threshold
minus weak reserve. The worst bright margin is the lowest permitted bright
limit minus highest receive minus bright reserve. Both nonnegative is within
the declared bounds; equality leaves zero spare margin. A failed side is
distinct from an unresolved side. If even the optimistic receiver window
is empty after reserves, it cannot pass. Evaluating independent corners does
not give the probability of an unfavorable combination.

## Separate length, padding and service

A positive slope can produce a minimum length under overload and a maximum
length under sensitivity. If the bounds cross there is no guaranteed length.
A zero slope may leave a mathematical upper endpoint unbounded; that is not
a physical transmission claim. At fixed distance extra loss can improve the
bright side while spending weak-side margin. A nominal added loss with
symmetric tolerance must satisfy the weak and bright limits at opposite
tolerance edges. This models a scalar pad only, not dispersion, reflections,
receiver eye closure, FEC, protocol compliance, or safety qualification.

```sh
PYTHONPATH=src python -m oma.optical_window_io \
  docs/research/fixtures/optical-window-synthetic.json
```

The invented unpadded range is **0.15–0.25 m inclusive**. At 0.025 m it is
too bright across the stated bounds, and at 0.40 m too weak. A synthetic
3 dB option with ±0.25 dB error clears both corners at the shorter point;
the 8 dB candidate makes it too weak. None of these values specify real
hardware. The tool withholds numeric results on scope mismatches and does
not compare energy. See the separate [matched-link study](matched-link.md)
and its service assumptions before interpreting any power ranking.

## Optical modulation amplitude versus average power

The Coherent [FTLF1436W5BTD datasheet, p. 5, §IV
and notes 3/5](https://www.coherent.com/resources/datasheet/networking/optical-transceivers/sfp/ftlf1436w5btd-transceiver-ds.pdf#page=5)
illustrates distinct reference quantities: unstressed optical modulation
amplitude (the mark-minus-space power, abbreviated OMA in this context)
sensitivity -10.5 dBm at a stated 25.78 Gb/s, 5e-5 BER criterion;
average receive power is listed separately and marked informational.
The [FTLF8532P4BNV datasheet, p. 5, note 6](https://www.coherent.com/resources/datasheet/networking/optical-transceivers/sfp/ftlf8532p4bnv-transceiver-ds.pdf#page=5)
reports a 28.05 Gb/s line rate for its 32G Fibre Channel profile,
sensitivity defined at 1e-6 BER with FEC rather than 1e-12. Neither
module establishes any OMA project hardware parameter, 32 Gb/s raw
service, or matched delivered payload. Retain waveform, rate, error
criterion and FEC boundary together when qualifying sensitivity.

For an ideal balanced two-level intensity waveform, average power
is (P1+P0)/2 and modulation amplitude is P1-P0, in linear units.
For invented 100 microwatts average and ratios P1/P0 of 2 and 4,
the two amplitudes are 200/3 and 120 microwatts, respectively.
Against an illustrative 90 microwatt modulation-amplitude threshold
the first fails and the second passes, although both averages are 100.
This is arithmetic, not a measured eye/sensitivity result. Actual waveform
occupancy and levels, extinction ratio, dispersion, receiver noise and
test profile must be established before such a conversion is applicable.

## Identify the diagnostic quantity before interpreting a raw reading

[SNIA SFF-8472 Rev 12.5a](https://members.snia.org/document/dl/25916)
§8.8/Table 8-5 and §9.1-9.2 distinguish the receive power measurement type
at A0h byte 92 bit 3. A set bit denotes average input power; a clear bit
denotes modulation amplitude. Digital monitoring and calibration are
different flags. For internal calibration, the RX word in A2h
104-105 has 0.1 microwatt increments. An externally calibrated module
instead requires conversion using the calibration data. §9.1 requires
reading a multi-byte measurement coherently in a single read; §9.8
identifies the data-not-ready status bit at A2h 110. The extended
identification check code in §8.12 checks bytes 64-94 against byte 95.

The offline helper `oma.sfp_rx_diagnostic.decode_rx_diagnostic` takes
captured A0h 64-95, raw RX two-byte word, and status byte. It only
decodes internally calibrated supported data with matching extended
checksum and ready status; it does not apply vendor-specific external
calibration or access a device. A synthetic 1000 code (0x03e8) gives
100000 nanowatts under either measurement type, while flags 0x68 and
0x60 yield distinct average and modulation-amplitude labels. A checksum
mismatch, no monitoring, ambiguous calibration or not-ready sample is
refused. A zero code is not a zero physical input claim; retain the raw
code and withhold dBm. This is an encoding check, not independent proof
of capture coherency, device identity, calibration accuracy or optical
service. The monitor's output must not be used as calibrated channel
loss evidence. If a switch reports only a formatted power number, verify
its metric and conversion before using it rather than guessing a raw flag.

Replay these synthetic encoding controls with
`pytest -q tests/test_sfp_rx_diagnostic.py`. No hardware/connector was
accessed or powered for this review.
