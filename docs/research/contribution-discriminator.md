# OMA contribution and the result that would distinguish it

**Scope:** a research-positioning and falsification screen for the frozen
[matched-link method](matched-link.md), not a systematic literature review,
a priority claim, or a calibrated comparison.

## Prior art versus the current contribution

| Source and access checked | What the prior work establishes | Boundary relative to OMA |
| --- | --- | --- |
| Cho, Kapur & Saraswat, JLT 22 (2004), 2021–2033, [publisher abstract](https://opg.optica.org/jlt/abstract.cfm?uri=JLT-22-9-2021), [DOI](https://doi.org/10.1109/JLT.2004.833531); DOI also confirmed from Liu et al. reference 8. Full text not accessed. | Analytical electrical/optical interchip comparison with SPICE checks where available, explicitly considering bandwidth, length and BER. A reported example is a modeled 43 cm power crossing at 6 Gb/s and 100 nm CMOS. | The idea of an electrical/optical crossover and incorporating endpoint electronics or channel feasibility is established. OMA's fixed-rate utilization decision is not that length crossing. Its assumed 32 Gb/s coefficients are not Cho's device model. |
| Reviriego et al., NFOEC (2010), [JThA51](https://doi.org/10.1364/NFOEC.2010.JThA51), [publisher abstract](https://opg.optica.org/abstract.cfm?uri=NFOEC-2010-JThA51). Full text not accessed. | Already compares fiber with copper transceivers implementing Energy Efficient Ethernet at 10 Gb/s. | Media comparison and load-dependent power policy are not new. An OMA result must freeze operational PHY/power profiles, not infer activity from average offered load or port type. No numerical result is imported from this abstract. |
| Liu et al., *Polymers* 16 (2024), 3350, [DOI/full text](https://doi.org/10.3390/polym16233350), §§4–5/Figs. 14–15. | Measured bandwidth-length product above 57.3 GHz·m for a 2.1 m spliced waveguide link at 850 nm under overfilled launch. A separate single-lane 100 Gb/s PAM4 test used a 1 m fabricated polymer path and a bit-error tester. | A fabricated optical board-scale channel and high-rate signaling already exist. These are optical channel and transmission results, not an OMA copper/optical pair with synchronized total electrical energy and useful delivery. Neither a 2.1 m 100 Gb/s claim nor an OMA loss/power coefficient follows. |
| Benyahya et al., MOSAIC, SIGCOMM (2025), [DOI](https://doi.org/10.1145/3718958.3750510), [author full text](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/08/benyahya25mosaic.pdf), §§5–7. | Physical parallel microLED prototype and distinct production power projections; see the existing [separation of those evidence boundaries](adaptive-idle-break-even.md). | It already addresses copper-versus-optics tradeoffs, compatible host interfaces and adaptive power. OMA has not reproduced that hardware, commercial host interoperability, or projected savings. |
| Jacob et al., IMC (2025), [DOI](https://doi.org/10.1145/3730567.3732920), [author full text](https://netsec.ethz.ch/publications/papers/2025_IMC_PowerModeling.pdf), §5, Table 2(b). | Empirically fitted switch base/port/transceiver and traffic terms; the rounded bit-rate coefficient is 8 pJ/bit for both 100G LR and passive DAC on their Nexus9336-FX2, while static and packet-rate terms differ. | Neither affine power accounting nor separating idle and traffic terms is novel. That coefficient is a switch forwarding slope, not total link energy, and matching it does not imply equal total slopes when packet terms differ. It is a counterexample to assuming optics has a smaller per-bit coefficient. |
| Pannier et al., Optics Express 34(11), 20833-20842 (2026), [DOI](https://doi.org/10.1364/OE.586228), [publication record](https://biblio.ugent.be/publication/01KV57YYEMBWVC70WYMY0EZ9VD), [authors' full-text copy](https://www.researchgate.net/publication/402558475_56-Gbs_3D-integrated_silicon_optical_transmitter_based_on_micro-transfer_printing), Section 4/Figs. 6-8. | Measured one-way integrated optical transmitter: 3.3 V x 39 mA + 5 V x 70 mA = 478.7 mW (reported about 480 mW driver); another approximately 30 mW for heaters. The stated 510 mW at 56 Gb/s gives 9.107 pJ per raw transmitted bit (reported 9.1). The 26.5625 and 28 Gb/s NRZ eyes did not use receive-side equalization; the 56 Gb/s NRZ and 28 GBd PAM-4 eyes used five-tap FFE at the sampling oscilloscope, with PAM-4 pre-distortion. | Heater power is already included; this is the transmitter subtotal, not the electrical energy of the external light source, a receiving endpoint or a complete two-end system. Eye results do not establish OMA useful-bit delivery or matched copper performance. Neither a 32 Gb/s coefficient nor separate idle/load values can be inferred from this operating point. |

The [board-level optical evidence review](board-optics-evidence-boundaries.md)
adds earlier Terabus, Immonen and Lamprecht demonstrations. The presence of
fully assembled optical PCBs and multiple high-rate lanes is established
prior art; reported lane throughput, optical channel losses, line-bit energy
and complete system energy are different quantities.

These publications provide context and competing design explanations;
none of their numerical values is used as an OMA calibration.

## Narrow, inspectable contribution as of this repository version

The frozen 20-case benchmark combines three explicit policy choices in
a runnable fixed-profile sensitivity method: (i) a common symmetric raw
rate, payload fraction and offered utilization; (ii) a separate simultaneous
worst-case scalar loss gate for each path; (iii) a strict sign test on
independent, closed endpoint power intervals, rather than choosing a winner
when uncertainty spans zero. The exact rational point/domain decisions and
the withheld output are inspectable, not hardware results. Matching the
model's positive ideal useful rate is not evidence of actual matched service.

Three outcomes show why this is useful as a transparent **decision audit**:

- A reproducible baseline contains 3 copper-lower, 3 optical-lower, 3 unresolved
  and 11 withheld cases (including idle). At 15 cm the strict optical region
  is above 55% utilization, given invented inputs. The joint loss-qualified
  reach of about 25.96 cm is not an energy crossing.
- The existing [matched-link counterfactuals](matched-link-controls.md) add
  0.18 W to the assumed optical idle interval and eliminate strict optical
  dominance, or add 3 dB to assumed copper fixed loss and withhold a
  previously comparable route. These are different mechanisms and are not
  component specifications.
- The later [timed roster](pilot-timed-roster.md) and
  [receiver evidence](pilot-receiver-evidence.md) make the analogous bench
  distinction between a plausible contrast and a qualified comparison:
  invalid or missing service, capture or meter windows cannot be promoted
  into measured rankings.

This combination is a repository-specific reproducible artifact and
experiment policy, not yet proof of a novel academic algorithm or superior
architecture. Optical transmission, conversion, polymer waveguides,
power/length comparison, workload effects, and uncertainty-based decisions
are not claimed as inventions. Neither Target A's low-rate framed prototype
nor a desktop Ethernet pilot establishes PCIe, DDR or GPU functionality.

## What would distinguish it experimentally

Run a predeclared matched bidirectional Gigabit experiment with stock,
supported endpoints. Retain the exact same switch-pair AC boundary and
meter settings, access paths and packet profile; change only the declared
uplink assemblies (transceivers plus medium). Establish each arm's
operational rate/duplex, route/module identity, loss and receiver window
where applicable, receipt integrity/service and synchronization. Perform
the same-medium reconnect control before the media comparison. Freeze
independent block roster, direction-specific delivered-rate tolerances,
practical minimum saving and uncertainty budget before acquisition.

First establish a qualified comparison at one offered profile; then,
if the aim is to test load-dependent ranking, independently sample a low
positive and a high feasible offered load plus a held-out interior point.
Keep accepted directional goodput and error/coverage criteria matched
between media at each point; count all delivered useful bits only over
the same half-open window as integrated AC energy.

For each qualified pair, let E be both switches' integrated energy and
B be total matched-window unique useful payload bits. Compare
E_opt/B_opt against E_cu/B_cu using separately justified bounds. A meaningful
optical advantage is established only if the conservative upper bound of
the ratio (optical energy/bit divided by copper energy/bit) meets a
predeclared saving threshold below one. A conservative reversed ranking
at low/high loads would establish opposite rankings at two tested operating
points, not continuous regions, a universal crossover, or its exact location. A lack
of reversal is a valid result; interval overlap, unqualified service or
uncontrolled PHY state remains unresolved. An interior holdout tests
the local fixed-profile affine approximation without fitting it to itself.

The experiment adds paired system-boundary evidence and a reproducible
acceptance/abstention record for the named equipment, not necessarily a
new general law. Independent hardware data at board scale, comparable
protocol/service and a supported electrical-optical interface are still
needed before any 32 Gb/s claim. No hardware or energy collection has
been performed for this contribution screen.
