# Electrical link qualification depends on the active PHY profile

The [optical PCB evidence](board-optics-evidence-boundaries.md) establishes
earlier fabricated optical paths, not a comparison against modern electrical
links. Two primary electrical studies were checked on 25 December 2026 IST.
They establish specific laboratory transceiver results; their values are
not calibrated inputs for OMA.

## What changes at a common raw bit rate

Li et al., *Integrated Circuits and Systems* 1(2), 109-118 (2024),
[DOI](https://doi.org/10.23919/ICS.2024.3423852),
[full paper](https://www.researchgate.net/publication/382090897_A_3125_Mbps-32_Gbps_JESD204C_Wireline_Transceiver_Back-Compatible_With_JESD204B_in_28_nm_CMOS),
§IV Fig. 13(c), §V: at 32 Gb/s, the measured receiver bathtub depends on
equalization on the tested channel. The reported Nyquist loss is 14.9 dB.

| Receiver configuration | Reported horizontal opening at BER 1e-12 | Time equivalent at nominal 32 GBd |
| --- | --- | --- |
| No receiver equalization | No qualified sampling phase | Not applicable |
| CTLE only | 0.12 UI | 3.75 ps |
| CTLE and three-tap DFE | 0.50 UI | 15.625 ps |

The last column is our conversion of the reported opening, with one NRZ
symbol taking 31.25 ps. It is not link latency or a confidence bound. CTLE
is continuous-time linear equalization; DFE uses earlier symbol decisions
to compensate intersymbol interference. Changing these changes the link
performance even though the raw data rate and channel are fixed.

The reported 203 mW comprises 50 mW TX and 153 mW RX, or 6.34375 pJ per raw
bit by arithmetic. The setup uses an external 16 GHz reference and an
off-chip regulator (§I); their full system input power is not established
by the chip total. The experiment does not provide the idle/load pair,
synchronized two-host payload or optical counterpart needed by OMA.

## A different profile, at the same symbol rate

Depaoli et al., *IEEE Journal of Solid-State Circuits* 54(1), 6-17 (2019),
[DOI](https://doi.org/10.1109/JSSC.2018.2873602),
[author manuscript](https://iris.unipv.it/retrieve/e1f104fd-1c0d-8c6e-e053-1005fe0aa0dd/3_JSSC2873602.pdf),
§IV Figs. 22-23 and Tables II-III: the loss from package to package was
16.8 dB at 16 GHz, including a 10.6 cm board channel, fixture traces,
connectors and cables. Their 32 Gb/s NRZ test with receiver CTLE reported
0.35 UI opening at BER 1e-12; the addition of a one-tap DFE permitted a
comparable opening on a 23 dB channel. The 64 Gb/s PAM4 test had 0.19 UI
opening at BER 1e-6 and a minimal opening at 1e-12. These are different
profile/criterion observations; 16.8 dB is not a per-length material loss,
and 23 dB is not a universal limit for copper.

At 64 Gb/s PAM4 (32 GBd, not the 32 Gb/s NRZ service) the authors' rounded
TX/RX figures are 2.1 and 2.8 mW per Gb/s. Their 60 mW clock-generation
block is shared by eight transceivers, giving the reported combined
5.02 mW/(Gb/s) after allocation. With the rounded figures treated as exact
for arithmetic, the allocation for eight lanes is 5.0171875 pJ/line bit.
If only one lane were active and full clock power hypothetically persisted,
the same allocation would be 5.8375 pJ/line bit. The one-lane case is our
counterfactual, not a measured alternative or prediction of clock gating.
Neither value is both independent endpoints' energy per accepted payload.

## Qualification conditions for the OMA comparison

- Declare symbol rate, coding, modulation profile, TX swing/FFE settings,
  receiver equalization, clock mode and operational link/error policy.
  A fixed raw rate is not a fixed implementation or signal-quality result.
- Store both the complex channel evidence at named calibrated reference
  planes and an error-qualified active-path result with that same profile.
  Do not divide fixture-inclusive insertion loss by nominal board length.
- Document whether components are shared and how many lanes are active.
  Count shared clock, retiming, power conversion and other common resources
  once at the chosen complete-system boundary, rather than copying a
  published per-lane allocation into a different utilization state.
- Obtain idle and traffic energy over the same accepted delivery window.
  A per-line-bit value, an eye opening, or a change in receiver setting alone
  cannot determine the [matched-link](matched-link.md) ranking.

The cited experiments support electrical feasibility at their demonstrated
conditions and explain why OMA's scalar loss gate and affine power model
must remain conditional. Neither experiment establishes a matched optical
advantage, a fabricated OMA link, or PCIe/DDR interoperability.
