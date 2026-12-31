# Board-level optical link evidence: channel, service and energy boundaries

This review uses primary research reports, accessed 25 and 31 December 2026 IST.
It is not a new measurement of OMA and does not calibrate the existing
32 Gb/s matched-link parameters. No source figure or measurement trace is
reproduced. Prior demonstrated optical PCBs constrain claims of novelty.

## Compare what was actually demonstrated

| Primary report | Board/channel evidence | Rate and energy boundary |
|---|---|---|
| Doany et al., SPIE 6899 (2008), [DOI](https://doi.org/10.1117/12.763670), [author copy](https://www.researchgate.net/publication/252183356_Waveguide-coupled_parallel_optical_transceiver_technology_for_Tbs-class_chip-to-chip_data_transmission), §4/Figs. 8-9 | 15 cm polymer path between two packaged optical modules; 16 lanes each way, 32 total, reported BER below 1e-12 at 10 Gb/s per channel, margin 3-6 dB | 160 Gb/s per direction by lane arithmetic; reported 13.5 mW per Gb/s per link (=13.5 pJ per line bit). Not two hosts' integrated AC energy or a matched copper experiment. |
| Doany et al., JLT 30(4), 560-571 (2012), [DOI](https://doi.org/10.1109/JLT.2011.2177244), [full-paper copy](https://www.academia.edu/6910621/Terabit_s_Class_Optical_PCB_Links_Incorporating_360Gb_s_Bidirectional_850_nm_Parallel_Optical_Transceivers), §VIII/Figs. 16-20 | 24 TX + 24 RX module, 48 waveguides; 15 channels per direction achieved the reported low-error result at 15 Gb/s | 225 Gb/s per direction of qualified lane rates, not the title's 360 Gb/s module capacity; 9.7 pJ/line bit/link. A separate thermal case used 3.5 W for one module with all channels powered. Neither supplies two-host useful-payload energy. |
| Immonen et al., ECOC 2016, pp. 1154-1156, [author copy](https://www.researchgate.net/publication/333420204_End-to-end_Optical_25Gbs_Link_Demonstrator_with_Embedded_Waveguides_90Out-of-Plane_Connector_and_On-board_Optical_Transceivers), Figs. 5/7 | 10 and 20 cm embedded polymer arrays; best loss 6.0 and 8.1 dB. Selected 25 Gb/s PRBS31 results respectively 8.2e-13 and 1.8e-7 BER. | 96 channels imply 2.4 Tb/s nominal installed capacity, not 96 simultaneous qualified payload streams. The 5.8 W figure is a transceiver specification, not an integrated energy measurement of this channel. |
| Lamprecht et al., IET Optoelectronics 15(2), 92-101 (2021), [DOI/full text](https://doi.org/10.1049/ote2.12017), §§5.1-5.4 | Electrical 1.8 cm DUT open eye at 112 Gb/s PAM4, with uncalibrated probe launches. Fabricated single-mode polymer waveguides about 0.6 dB/cm. Separate optical wire-bond assembly 50 Gb/s per channel. | The 5 pJ/bit at 50 Gb/s estimate is for an optical link based on flip-chip assemblies; not the measured 112 Gb/s electrical eye or matched total-path energy. |

The term "bidirectional aggregate" in both Terabus articles denotes the
per-direction sum in the reported configurations. For clarity, the arithmetic
sum of the qualified directional lane rates is 320 Gb/s (2008) and 450 Gb/s
(2012). These sums do not establish simultaneous full-duplex application goodput.
The latter table entry also distinguishes the installed 24 lanes per direction
from the 15 qualified lanes at the stated speed. Independent electrical access
to the channels and eye/BER evidence are not a synchronized application-service
receipt log. We have not obtained a comparable end-to-end copper energy
measurement from these works.

## Why the 10 and 20 cm observation cannot calibrate a loss slope

The Immonen report also gives a fabricated guide propagation figure of
0.08 dB/cm at 850 nm. Multiplying by the 10 cm difference gives 0.8 dB.
The difference of the two best array measurements is 2.1 dB, so the
residual is 1.3 dB if one subtracts that illustrative propagation increment.
Those best channels come from separate arrays with coupling/path variation;
this residual cannot be assigned to the connector, and dividing 2.1 dB by
10 cm does not establish a material attenuation coefficient.

For an illustrative line-error criterion of 1e-12, the reported selected
10 cm value is below the criterion while the reported selected 20 cm value
is above it. This is simple threshold arithmetic, not a confidence bound
or product-compliance decision. A raw line-rate eye or BER observation is
not matched useful data service. A real coupon program must separate cutback
propagation from fixed couplings and compare repeated paths, not infer fixed
coupling by comparing two best-channel samples.

## Temperature-specific coupling and error exposure

Sudo et al., ECTC 2026, pp. 642-647,
[DOI 10.1109/ECTC51846.2026.00109](https://doi.org/10.1109/ECTC51846.2026.00109),
describe a face-down silicon-photonic assembly with optimized mirror and
polymer-waveguide coupling. The publisher abstract reports operation at
32 Gb/s per lane without observed errors over its 0-70 C test range.
The abstract does not establish per-condition bit counts, dwell times,
simultaneous lane/direction exposure or matched copper energy. The detailed
measurement table was not accessed. This is a different package prototype,
not an OMA temperature rating, a zero BER guarantee or a model calibration.

For future Target B qualification, retain each settled test condition
and direction separately: sensor position and actual temperature band,
assembly identity, active lanes/directions, elapsed and covered observation
time, counted bits and errors, and missing or interrupted coverage.

An illustrative independent-bit control (not a published or OMA measurement)
shows why coverage matters. Assume zero observed bit errors at 32 Gb/s
for three invented conditions, each continuously observed as follows.
For a fixed condition and independent Bernoulli bit errors, the exact
one-sided 95% upper bound at zero errors is 1 - 0.05^(1/N), with N the
number of counted line bits.

| Condition | Observed seconds | Counted line bits | Individual 95% upper bound |
|---|---:|---:|---:|
| A | 1 | 32,000,000,000 | 9.36e-11 |
| B | 300 | 9,600,000,000,000 | 3.12e-13 |
| C | 300 | 9,600,000,000,000 | 3.12e-13 |

Combining the 601 s as one common-rate experiment gives 1.56e-13,
but that cannot bound the worst of three potentially different error rates.
For simultaneous 95% coverage of all three point bounds, a conservative
equal Bonferroni allocation uses 0.05/3 instead of 0.05, giving 1.28e-10
and 4.26e-13 for the short and each long exposure, respectively. This
does not cover untested temperatures or burst-correlated errors. See the
[NIST exact binomial interval background](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm).
No temperature, duration or BER acceptance target is imposed on the initial
Gigabit shakedown by these examples.

## Consistent accounting for future OMA evidence

- Record installed and individually qualified TX/RX channels, their line rates,
  modulation, actual simultaneously active channels and accepted useful bits.
- Keep per-channel optical loss, receiver margin and measured error evidence
  separate from a platform's aggregate service and power boundary.
- Keep measured, modeled, specified and inferred energy quantities in separate
  columns. Use complete matched system/window energy and unique delivered
  payload for the paired comparison, not a raw-rate denominator or module nameplate.
- Keep vendor/probe launch calibration, temperature, couplings and iteration
  specific to the observed assembly. Do not transplant coefficients across
  wavelengths, guide types, board fabrication processes or lane profiles.

This evidence strengthens the feasibility case for embedded optical paths
while ruling out a generic novelty claim about optical motherboards.
The OMA contribution remains the [decision audit and proposed falsification
experiment](contribution-discriminator.md), rather than a claim to have
invented polymer optical PCBs or to have matched their physical performance.
