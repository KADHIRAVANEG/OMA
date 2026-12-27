# Joint optical route evidence, beyond steady loss

A route's scalar power budget and its time-dependent response are different
constraints. The [receiver and channel gates](optical-channel-allowance.md)
do not constrain how optical power is distributed across sampling intervals.
Mode-selective attenuation can remove delayed components at the cost of
received power; the layout with the smallest measured loss need not be the
layout with the largest dynamic margin.

## Source-specific configurations

[Chen et al., JLT 34(12), 2934-2940 (2016), DOI](https://doi.org/10.1109/JLT.2015.2500611)
([author copy](https://www.researchgate.net/publication/280986556_High-Bandwidth_and_Large_Coupling_Tolerance_Graded-Index_Multimode_Polymer_Waveguides_for_On-Board_High-Speed_Optical_Interconnects)),
Sec. III and Figs. 3-6, compare different launch conditions and guides.
The following rows record the reported boundaries, not an OMA test.

| Guide and source | Steady insertion loss | Dynamic evidence |
| --- | --- | --- |
| 105.5 cm spiral, 850 nm, 50/125 micrometer MMF launch, no mode mixer | ~5.3 dB, points A to B | Above 70 GHz*m bandwidth-length product (BLP) for the stated roughly +/-10 micrometer offset region |
| Same spiral and wavelength, with mode mixer | ~6.6 dB, points A to B | About 65 GHz*m in the stated offset region |
| 19.2 cm reference guide, 787 nm, restricted objective launch | Normalized coupling-loss map, not the spiral's absolute loss | Above 100 GHz*m over a region of roughly 18 by 20 micrometers |

Do not join the reference guide's BLP to the spiral's absolute loss.
The first two rows summarize the source's route-level results; use the
pointwise loss and dispersion evidence at the same launch position if
qualifying an offset corner, not the reported nominal absolute loss at
every offset. BLP is bandwidth multiplied by path length, not an
achieved line rate, endpoint BER or useful application rate.

[Chen et al., OFC 2016 W1E.3, Secs. 2-3, Fig. 4](https://arxiv.org/pdf/1611.02723#page=3)
studied the effect of bends using siloxane guides on silicon. Their 5 mm
variable-radius example had BLP above 60 GHz*m with about 1.9 dB excess
loss relative to the corresponding straight guide; their 11 mm example
had BLP above 50 GHz*m and about 0.7 dB excess. Each bend structure also
contained two fixed-radius bends. Dispersion came from 787 nm pulse
measurements; loss came from maximum-transmission-aligned 850 nm VCSEL
measurements. The opposite directions in bandwidth and loss motivate a
joint screen, but are not one operating observation or a transferable
bend-radius rule for an OMA PCB.

## Negative control: identical steady loss, different sample histories

Consider an invented sampled intensity y[n] = a*x[n] + b*x[n-1],
where x is 0 or 1, a and b are nonnegative and the sample phase is fixed.
This omits receiver noise, optical coherence, equalization, coding and
all actual channel measurements. The steady gain is a+b. For a
memoryless fixed threshold, the separation of the lowest current-one
sample from the highest current-zero sample is a-b.

| Toy route | Current tap a | Previous tap b | Steady gain | Calculated loss | Sampled separation |
| --- | --- | --- | --- | --- | --- |
| A, prompt | 1/4 | 0 | 1/4 | 6.0206 dB | 1/4 |
| B, delayed | 1/8 | 1/8 | 1/4 | 6.0206 dB | 0 |
| C, late component removed | 1/8 | 0 | 1/8 | 9.0309 dB | 1/8 |

With the toy launch 0 dBm, receiver window -10 to 0 dBm and channel
cap 10 dB, all three pass the existing scalar screens. B's current
zero after a one and current one after a zero are identical at 1/8;
no fixed noiseless memoryless threshold can distinguish those histories.
Removing B's delayed term worsens steady loss by ~3.0103 dB and opens
a sampled separation of 1/8. These are exact binary-history comparisons
in the stated toy, not a physical impulse-response fit or measured eye,
BER estimate, or verdict for an equalized receiver.

Reproduce the scalar screen and all four symbol histories from the root:

```sh
PYTHONPATH=src python -m pytest -q tests/test_optical_dynamic_control.py
```

## Neighbor activity is a separate qualification condition

[Rubuls et al., IEEE Access 14, 129103-129119 (2026), DOI](https://doi.org/10.1109/ACCESS.2026.3725486)
([publisher abstract](https://ieeexplore.ieee.org/document/11660440)) modeled
parallel 1550 nm polymer guides with a 224 GBaud PAM4 signal. Their modeled
interference depends on guide spacing, overlap length and polarization; a
crosstalk figure is insufficient without the received power, channel loss and
receiver noise. This is simulation prior art, not a measured 224 GBaud PCB
link or a transferable spacing requirement. A distinct analysis by
[Duong et al., IEEE TVLSI 24(7), 2475-2487 (2016), DOI](https://doi.org/10.1109/TVLSI.2015.2511039)
([institutional abstract](https://repository.hkust.edu.hk/ir/Record/1783.1-77765))
includes coherent and incoherent interference in microresonator-based
interconnects; its component or network results do not characterize OMA.

A simple constructed example explains why isolated leakage power alone
cannot guarantee receiver margin. Normalize the desired field amplitude to
one. A co-polarized same-frequency interfering field of amplitude 0.1 would
deliver 1% of the desired power (-20 dB) if tested alone. With both fields
present, ideal square-law detection gives normalized instantaneous power
`1.01 + 0.2*cos(phase)`, spanning 0.81 to 1.21. An incoherent or sufficiently
averaged beat term instead gives mean power 1.01, not an instantaneous bound.
The corresponding coherent extrema are about -0.915 dB and +0.828 dB
relative to the desired field alone. These are invented normalized field
values, not a link penalty, BER prediction, launch specification or OMA
measurement. The example does not assume that a particular polymer path
is coherent or that the physical receiver follows the toy.

For a later authorized array experiment, keep the victim path, receiver,
launch, alignment, temperature and useful service fixed. Compare independently:

| Neighbor configuration | Comparison purpose |
| --- | --- |
| Off | Isolated reference; retain noise, loss and actual error exposure |
| Powered, unmodulated | Distinguish a powered background from active modulation |
| Independently modulated | Record the applied pattern and victim sampling/error response |
| Matched driven nonadjacent control, if available | Help separate local optical coupling from shared thermal/electrical changes |

Use the same calibrated power reference, record actual relative source
wavelength/coherence and polarization configuration where applicable,
retain the matched dynamic capture and directional bit exposure, and
repeat at justified channel/temperature corners. Recheck launch and
victim service rather than assuming the neighbor does not change either.
No single favorable configuration establishes simultaneous qualified
payload across the bundle. Link-level margin, error qualification and
system energy remain separate evidence gates. No fabrication or lab
measurements have been performed.

## Future route worksheet and decision

For a selected directional link, fill one row per physical operating
configuration, with independent raw references for each type of evidence.
Do not construct a row by borrowing another route's best measurement.

| Required entry | What to retain |
| --- | --- |
| Physical configuration | Specimen and lot ID, actual length and geometry, direction, layer and end treatment, connector state, neighboring route activity if applicable |
| Optical conditions | Wavelength/source spectrum, input launch/offset, collection, fixed reference planes, operating temperature and stress state |
| Steady screen | Loss interval and measurement reference, launch/receive metric, sensitivity/overload and channel cap with sourced applicability |
| Dynamic screen | Pulse/transfer response or eye evidence, measurement/instrument reference, matched wavelength, launch/offset and collection; report uncertainty and bandwidth definition |
| Service and decision | Applicable rate, modulation, receiver/equalization, error/exposure and delivered-payload criterion, protocol profile, separately recorded verdicts |

Label missing or configuration-incompatible evidence unresolved for the
joint route screen, even if the available visual or scalar result is good.
Use no numerical dynamic threshold until its applicable endpoint/service
requirement is sourced. A joint channel result does not itself establish
error-qualified endpoint service, useful delivery or comparative AC energy.
The frozen OMA model and physical validation status remain unchanged.
