# Evidence register: 32 Gb/s board-scale transport

**Literature screen, not OMA hardware results.** These reports constrain the
[matched-link study](matched-link.md); they are not matched input cases.

| Source | Published setup | Power and error boundary | Use |
| --- | --- | --- | --- |
| [Proesel et al., IEEE JSSC, 2018](https://doi.org/10.1109/JSSC.2017.2778280) | 32 Gb/s NRZ, 850 nm multimode VCSEL optics, 14 nm FinFET; intended for first-level package optical I/O | 3.3 pJ/raw bit TX plus 1.4 pJ/raw bit RX; 12.9 dB optical-modulation-amplitude margin at BER 10⁻¹² with PRBS31 | Same-rate optical anchor, not symmetric full-duplex power or measured OMA reach |
| [Gangasani et al., IEEE JSSC, 2014](https://research.ibm.com/publications/a-32-gbs-backplane-transceiver-with-on-chip-ac-coupling-and-low-latency-cdr-in-32-nm-soi-cmos-technology) | 32 Gb/s equalized electrical backplane, 32 nm SOI, 4-tap FFE and 15-tap DFE | 30 dB electrical channel loss and BER below 10⁻¹²; reported 21 mW/(Gb/s) at 1 V | Same-rate electrical feasibility example for a different channel class; no board length or common power boundary established by the abstract |
| [UCLA dissertation, ch. 4 §4.4 and Table 2](https://escholarship.org/uc/item/8tf9q4x4) | 32 Gb/s/pin with 16-QAM at 8 Gbaud, 28 nm HPC, 101.6 mm of FR-4 | 28 mW for the stated on-chip TX, RX and clocking blocks, with a common external RF clock; BER below 10⁻⁸ estimated from eye/SNR | Board-scale copper reach example; different modulation, clock boundary and error evidence |

Common numerical bit rate does not match power scope, directions, channel,
error criteria, or delivered payload. Optical modulation-amplitude margin is
not interchangeable with electrical insertion-loss tolerance. Do not double
headline power to infer full-duplex power: clocks, bias and lasers may be shared.

A calibration case needs measured or independently bounded channel geometry
and loss, error criterion, payload efficiency, both endpoint rail powers at
idle and multiple offered loads, and uncertainty. Report input-to-output
latency separately from protocol/queue delay: a 12,000-bit frame at 32 Gb/s
takes **375 ns to serialize**, before propagation, conversion or retiming.

There is no demonstrated copper–optical energy winner for OMA. Retain the
hypothetical file to exercise the method, not to fill gaps in measured data.
