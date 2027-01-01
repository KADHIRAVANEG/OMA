# OMA research history

This is the chronological research record for Optical Motherboard Architecture.
Dates and times use India Standard Time (UTC+05:30). A completed documentary
or software milestone is not a claim of validated hardware. The authoritative
technical details remain in their linked specifications, evidence reports and
pull requests. The [development roadmap](../docs/roadmap.md) describes planned
work; this history records work actually completed.

## Baseline - 26 December 2026, 10:06 IST

The snapshot immediately before the history folder was created is main commit
[1786103](https://github.com/KADHIRAVANEG/OMA/commit/1786103bba0b9c4617cdd739c1affc4ec0377607).
At this cutoff, the research study has completed Phase 2 and Phase 3 is in
offline experimental preparation. Phase 4 and Phase 5 remain research concepts.
The following timeline is the initial evidence-backed index; the comprehensive
chronology will be expanded at the 27 December manuscript checkpoint.

| Date | Completed work | Evidence and boundary |
| --- | --- | --- |
| 8 Dec | Carrier concept and nominal mechanical fit gauge | [PR #4](https://github.com/KADHIRAVANEG/OMA/pull/4); visualization/CAD, not an assembled optical motherboard |
| 16 Dec | Research CI and reproducibility controls | [PR #11](https://github.com/KADHIRAVANEG/OMA/pull/11), [testing evidence](../docs/testing-report.md) |
| 22 Dec | Replayed all 20 hypothetical matched-link cases; prepared 13-page author-review manuscript | [Matched-link method](../docs/research/matched-link.md); no physical measurements |
| 24 Dec | Documented roadmap checkpoints, A1 interface boundaries, firmware recovery and local software-only IPv4 rehearsal | [PR #102](https://github.com/KADHIRAVANEG/OMA/pull/102), [Target A interface review](../docs/architecture/target-a-a1-interface-review.md), [Target B interface](../docs/interfaces/target-b-cm5-ethernet-stage.md) |
| 25 Dec | Repeated local IPv4 acquisitions, offline KiCad and AVR/host firmware verification | [PR #134](https://github.com/KADHIRAVANEG/OMA/pull/134), [PR #150](https://github.com/KADHIRAVANEG/OMA/pull/150), [offline closeout](../docs/verification/target-a-offline-closeout.md); optical operating window still fails |
| 26 Dec | Audited source boundaries, optics and copper qualification, statistics and mechanical seating | [PR #161](https://github.com/KADHIRAVANEG/OMA/pull/161), [PR #163](https://github.com/KADHIRAVANEG/OMA/pull/163), [PR #164](https://github.com/KADHIRAVANEG/OMA/pull/164), [PR #165](https://github.com/KADHIRAVANEG/OMA/pull/165); no real link measurements |

The 26 December baseline has 1,119 passing Python tests, both exact-head
GitHub Actions workflows passed and an unchanged 20-case model digest:

`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`

The numerically worked model is conditional on its declared 32 Gb/s per
direction input and does not establish measured OMA throughput, energy,
physical BER or motherboard interoperability. The source code and independent
replay are described in [matched-link audit](../docs/research/matched-link-audit.md).

## Comprehensive checkpoint - 27 December 2026, 00:00 IST

This document records work completed through the end of 26 December IST.
The technical cutoff is main revision
[`b25cb200df8dde5d9465150fdbd5c1e9bbf534d8`](https://github.com/KADHIRAVANEG/OMA/commit/b25cb200df8dde5d9465150fdbd5c1e9bbf534d8),
merged on 26 December at 22:10:10 IST. The history update itself is separate
from this research evidence cutoff.

- [Complete retained Git index](merged-pr-index.md): 589 non-merge commits,
  177 first-parent entries, including 168 merged PR records. Counts include
  documentation and engineering work, not 589 research experiments.
- 22 non-merge commits on 26 December, including the history
  initialization. See the retained index for their actual dates and PRs.
- 1,241 passing Python tests on the last technical head; Ruff, formatting,
  mypy and the recorded hardware evidence manifest also passed.
- Exact-head [Research foundation checks](https://github.com/KADHIRAVANEG/OMA/actions/runs/51976500356)
  and [Portable hardware design checks](https://github.com/KADHIRAVANEG/OMA/actions/runs/51976500404)
  passed for [PR #177](https://github.com/KADHIRAVANEG/OMA/pull/177).
- Original 20-case report SHA-256 remains
  `9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
- Editorial status uses the last verified mailbox observation at 13:25 IST
  on 26 December, not a new inbox check at midnight.

## Comprehensive chronological research record

The goal is to investigate whether selected motherboard data paths can benefit
from optics while retaining electrical compute, power, control and local-memory
interfaces. It is a hybrid architecture study, not a claim that conventional
motherboards can already be replaced. Initial visualizations were intended to
communicate the architecture rather than certify a functional PCB.

| Date (IST) | Milestone and evidence | What it establishes |
| --- | --- | --- |
| 4 Dec | [Initial repository](https://github.com/KADHIRAVANEG/OMA/commit/be0f452), [simulation foundation and 3D workbench](https://github.com/KADHIRAVANEG/OMA/commit/36c3eba), [M0/M1 design candidate](https://github.com/KADHIRAVANEG/OMA/commit/0a07abc) | Initial analytical electrical/optical models, configurable scenarios, topology workbench, circuit/RTL/firmware engineering candidate and portable checks. No hardware assembly. |
| 8 Dec | [#1](https://github.com/KADHIRAVANEG/OMA/pull/1) matched-link benchmark, [#2](https://github.com/KADHIRAVANEG/OMA/pull/2) Blender/GLB showcase, [#3](https://github.com/KADHIRAVANEG/OMA/pull/3) published evidence and design gates, [#4](https://github.com/KADHIRAVANEG/OMA/pull/4) CM5 carrier concept and separate inspectable original model | Reproducible hypothetical sensitivity study plus nominal concepts. Published measurements were from other hardware, not OMA. |
| 9 Dec | [#6](https://github.com/KADHIRAVANEG/OMA/pull/6) strict comparison ties | Fixed an equality boundary without changing the sampled classifications. |
| 15-16 Dec | [Engineering workbench and drawings](https://github.com/KADHIRAVANEG/OMA/commit/75be5fd), [blueprint recovery](https://github.com/KADHIRAVANEG/OMA/commit/4ea3ca9), [#11](https://github.com/KADHIRAVANEG/OMA/pull/11), [#12](https://github.com/KADHIRAVANEG/OMA/pull/12), [#16](https://github.com/KADHIRAVANEG/OMA/pull/16), [#18](https://github.com/KADHIRAVANEG/OMA/pull/18) | Printable nominal mechanical artifacts, independent replay/CSV/provenance, hypothetical power and loss controls, initial matched-service/uncertainty gates. |
| 18 Dec | [#19](https://github.com/KADHIRAVANEG/OMA/pull/19) through [#28](https://github.com/KADHIRAVANEG/OMA/pull/28) | Timing uncertainty, drift, predecessor/transition effects, meter coverage, independent capture identity, network ceiling, receiver evidence, practical savings and readiness. Proposed Gigabit bench only. |
| 19 Dec | [#29](https://github.com/KADHIRAVANEG/OMA/pull/29), [#31](https://github.com/KADHIRAVANEG/OMA/pull/31), [#33](https://github.com/KADHIRAVANEG/OMA/pull/33), [#34](https://github.com/KADHIRAVANEG/OMA/pull/34), [#38](https://github.com/KADHIRAVANEG/OMA/pull/38), [#39](https://github.com/KADHIRAVANEG/OMA/pull/39) | Same-medium reconnect controls, directional workload, two-sided optical receiver/channel limits, exact zero-event statistics and meter/clock integration. |
| 20 Dec | [#50](https://github.com/KADHIRAVANEG/OMA/pull/50), [#51](https://github.com/KADHIRAVANEG/OMA/pull/51) | Matched leg timing and coupon propagation separated from fixture loss; further load/energy and service controls. |
| 21 Dec | [#59](https://github.com/KADHIRAVANEG/OMA/pull/59), [#60](https://github.com/KADHIRAVANEG/OMA/pull/60) | Coextensive loaded Gigabit replay and accumulated meter export checks. Synthetic controls do not count as measured switch pairs. |
| 22 Dec | [#70](https://github.com/KADHIRAVANEG/OMA/pull/70) first operator run card; independently verified frozen simulation package | Planned hardware operator workflow and a private review manuscript with reproducible model outputs. |
| 23 Dec | [#84](https://github.com/KADHIRAVANEG/OMA/pull/84) ten-day research sprint; [#89](https://github.com/KADHIRAVANEG/OMA/pull/89), [#94](https://github.com/KADHIRAVANEG/OMA/pull/94) | Stronger prior-art and adaptive idle boundaries; distinguish independent offered schedules from local receiver stalls. Defined future OMA Link and OMA Fabric research tracks, neither deployed nor an Internet replacement. |
| 24 Dec | [#97](https://github.com/KADHIRAVANEG/OMA/pull/97), [#102](https://github.com/KADHIRAVANEG/OMA/pull/102), [#106](https://github.com/KADHIRAVANEG/OMA/pull/106), [#108](https://github.com/KADHIRAVANEG/OMA/pull/108), [#113](https://github.com/KADHIRAVANEG/OMA/pull/113), [#114](https://github.com/KADHIRAVANEG/OMA/pull/114), [#122](https://github.com/KADHIRAVANEG/OMA/pull/122) | Component/system power distinction, requested ASCII hyphen consistency, independent rule-check versus hardware-closure verdicts, UART recovery, prior-art contribution, software-only IPv4 replay, true-size CM5 orientation card. |
| 25 Dec | [#128](https://github.com/KADHIRAVANEG/OMA/pull/128), [#134](https://github.com/KADHIRAVANEG/OMA/pull/134), [#136](https://github.com/KADHIRAVANEG/OMA/pull/136), [#137](https://github.com/KADHIRAVANEG/OMA/pull/137), [#141](https://github.com/KADHIRAVANEG/OMA/pull/141), [#146](https://github.com/KADHIRAVANEG/OMA/pull/146), [#150](https://github.com/KADHIRAVANEG/OMA/pull/150), [#151](https://github.com/KADHIRAVANEG/OMA/pull/151), [#154](https://github.com/KADHIRAVANEG/OMA/pull/154), [#155](https://github.com/KADHIRAVANEG/OMA/pull/155) | Measurement rigor, actual local IPv4 repeatability and phase trace, native firmware fixes/clock analysis, offline A0 design verification, published optical and electrical profile evidence, simultaneous mount geometry. No physical link validation. |
| 26 Dec | [#156](https://github.com/KADHIRAVANEG/OMA/pull/156)-[#165](https://github.com/KADHIRAVANEG/OMA/pull/165) source/feasibility, [#166](https://github.com/KADHIRAVANEG/OMA/pull/166) history initiation, [#167](https://github.com/KADHIRAVANEG/OMA/pull/167)-[#177](https://github.com/KADHIRAVANEG/OMA/pull/177) replay, numerical/source and report isolation gates | Optical diagnostics, copper passivity/profile, FEC and error exposure distinctions, coupon handling, mechanics and EEE; recovered legacy simulation corrections; duplicate/mistyped input rejection, explicit comparison identity, joint receiver/channel feasibility, source-specific timing, matched aggregate rates, distinct sweep coordinates and fresh output directories to prevent mixing evidence from different runs. Recovered existing local capture archives and replayed all 16 byte-identically. |

The [retained Git index](merged-pr-index.md) records the actual project milestones and merged
PRs individually. Its daily non-merge counts are a record of commits, not trial
counts. The Dec 24 punctuation commit is explicitly style-compliance work, not
a research experiment. The project follows distinct research branches, exact
head checks and merge to main. Count the evidence categories separately.

## Technical assets and evidence boundaries

| Asset or research track | Location and current boundary |
| --- | --- |
| Model and original data | [Frozen matched-link assumptions](../benchmarks/matched-link-hypothetical.json), [method](../docs/research/matched-link.md), [audit](../docs/research/matched-link-audit.md). Frozen independent replay revision [`dfbfe32279bd1643ac700276a01b465bbdccfe41`](https://github.com/KADHIRAVANEG/OMA/commit/dfbfe32279bd1643ac700276a01b465bbdccfe41), 20 conditional cases at 32 Gb/s per direction; comparison of matched service and power bounds, not device measurements. |
| Original OMA and CM5 models | [Blender files and source](../visualization/blender/), original and CM5 carrier showcases, [STEP/STL/GLB](../cad/). Showcases depict architecture, not manufacturing authority. |
| Printable dimensions and fit | [Rev2 nominal fit gauge](../cad/cm5-fit/oma-cm5io-r2-fit.stl), [drawing PDF](../docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf), [orientation card](../docs/mechanical/OMA-CM5-R2-ORIENTATION-CARD.pdf), [mount screen](../docs/mechanical/CM5-MOUNT-PITCH-SCREEN.md). Nominal 160 x 90 x 1.6 mm plate, eight 2.7 mm holes; fit, actual case/support dimensions, connector mating and thermal clearance unverified. |
| Target A low-rate optical adapter | [Engineering candidate](../hardware/prototype/README.md), [native schematic](../hardware/prototype/schematics/oma_link_adapter.kicad_sch), [routed PCB](../hardware/prototype/pcb/oma_link_adapter.kicad_pcb), [manifest and checks](../docs/verification/hardware-checks.md), [offline closeout](../docs/verification/target-a-offline-closeout.md). A0 loss/drive gate fails, not fabrication-ready; A1 pin/net and power-state review is a separate unqualified candidate. |
| Target A firmware | [Diagnostic implementation](../firmware/README.md), [UART interface](../docs/interfaces/prototype-uart.md), [directional exposure](../docs/verification/target-a-directional-exposure.md). Native tests and AVR compile cover software recovery and consistency; no two physically flashed endpoints or real optical BER. |
| Target B Gigabit pilot | [CM5 Ethernet stage](../docs/interfaces/target-b-cm5-ethernet-stage.md), [operator card](../docs/research/pilot-operator-run-card.md), [physical path](../docs/research/pilot-physical-path.md). Two matched switch/port configurations and one total switch energy boundary, same-medium repeatability prior to copper/fiber comparison. Lab access unavailable; equipment and meter availability unconfirmed; local AF_INET/SOCK_DGRAM software rehearsals are not measured Ethernet or CM5 service. |
| Published feasibility | [Board optics](../docs/research/board-optics-evidence-boundaries.md), [electrical profile](../docs/research/electrical-link-profile-evidence.md), [contribution discriminator](../docs/research/contribution-discriminator.md). Distinguish externally published optical lane measurements from OMA; optics may be advantageous under stated assumptions, but no general crossover or "first" claim. |
| Protocol research | [Interfaces](../docs/architecture/interfaces.md), [roadmap](../docs/roadmap.md). Experimental local OMA Link and separate OMA Fabric overlay over existing IP planned; no standard, public network test, custom cryptography, PCIe/DDR compatibility or transport deployment claimed. |

### Model result and physical gates

At the hypothetical 32 Gb/s per direction design point, 90% useful payload
fraction gives an aggregate full-load useful ceiling of 57.6 Gb/s. In the
specified loss-qualified 5, 15 and 25 cm cases, the conservative bounds favor
copper for 0 < utilization < 0.20, optical for utilization > 0.55 through
full load, and withhold a strict ranking in between. The approximately 25.96 cm
limit is a joint loss qualification reach, not an energy crossover distance.
The matched ranking is withheld at 35 cm (uncertain copper margin,
-4.70 to +1.45 dB) and at 45 cm (copper over budget for all declared
inputs, -9.90 to -2.85 dB). Neither is an optical energy win. At zero
traffic, energy per delivered bit is undefined. The frozen digest is
unchanged. No physical optical, copper or motherboard measurement follows.

The December 25 offline A0 checkpoint recorded KiCad ERC/DRC/parity with
zero findings in each configured rule check; host C sanitizer tests and
AVR 7.3.0 build passed. These are distinct evidence categories. Reference
A0 overload margin is -1.4 dB (-2.4 dB with reserve) and A-05 fails.
No physical validation or fabrication approval. Separate A1 low-current
reference screening is conditional, not an electrical drop-in replacement
or proven dynamic waveform. Power sequencing, safety and receive/timing
qualification remain unresolved. The 250 kbaud UART proof concept is not
the high-rate model, PCIe or DDR.

The current development status remains Phase 2 comparative modeling complete
for the conditional study; Phase 3 offline experimental preparation active
but physical prototype and measurement blocked; Phase 4 optical PCB and
Phase 5 integration are research directions. The [M0-M6 engineering
status](../docs/verification/milestone-status.md) is a separate design
readiness scale, not an extra set of verified phases.

### Repository decisions
Earlier [#7](https://github.com/KADHIRAVANEG/OMA/pull/7) and
[#10](https://github.com/KADHIRAVANEG/OMA/pull/10) were closed unmerged on
26 Dec after the recoverable simulation fixes and selected Light Key
identity were already on main; their original branches were retained. #167
recovered the distinct simulation corrections while preserving newer
firmware. [#5](https://github.com/KADHIRAVANEG/OMA/pull/5),
[#8](https://github.com/KADHIRAVANEG/OMA/pull/8) and
[#9](https://github.com/KADHIRAVANEG/OMA/pull/9) remained open at the 27 December checkpoint; #5 was non-draft,
#8 and #9 were drafts; do not equate unmerged drafts with missing milestones.
Website development is maintained separately from this research record; the public
showcase is [OMA Research](https://oma-research.vercel.app/). No website
deployment is claimed here. Important public technical documents remain
under docs/; this history indexes rather than duplicates them. Preserve
All Rights Reserved and separate public evidence from unpublished papers.

### Research validation already performed

The [Unix datagram control](../docs/research/pilot-local-repeatability.md)
on 24 December preserved all eight predeclared ABBA/BAAB captures; the
no-planned-pause arm retained 799/800 payloads per direction and the paused
arm 585/800, with explicit local send refusals. The separate
[IPv4 loopback control](../docs/research/pilot-ipv4-rxq-repeatability.md)
on 25 December preserved eight more runs: the no-planned-pause arm
retained 1,597/1,600 planned duplex payloads, the paused arm 1,163/1,600.
Run 6 had all 400 sends return successfully but only 398 exact receipts.
This is why a successful send is not delivered service. A further
[eight-run collector phase control](../docs/research/pilot-collector-phases.md)
kept the original trace-off/trace-on roster and separate replay evidence.
The 16 IPv4/phase replay outputs were recovered and rechecked on
26 December, not collected afresh. All are observations in a local
software environment, not tests of Ethernet, optical links, power,
physical errors, or two independent hosts.

The prior-art review documents external polymer-waveguide link
measurements, electrical equalization experiments, differences between
line-bit and useful-bit energy, and receiver/channel boundaries. The
[board optics review](../docs/research/board-optics-evidence-boundaries.md)
includes the 2008 and 2012 IBM optical PCB reports, 2016 25 Gb/s embedded
guide demonstrator, and the 2021 integration study.
The [electrical link review](../docs/research/electrical-link-profile-evidence.md)
addresses equalization, modulation, and power accounting. Published
measurements are precedents and comparison context, not prototype
results. The [workload energy boundary](../docs/research/workload-energy-boundary.md),
[paired measurements](../docs/research/paired-link-measurements.md)
and [operator run card](../docs/research/pilot-operator-run-card.md)
record the controls needed to test the conditional ranking. The
[contribution discriminator](../docs/research/contribution-discriminator.md)
defines an evidence-based comparison that can withhold a ranking rather
than assuming one technology is always superior.

Native A0 design verification includes 15 reviewed hardware requirements,
an AVR program image of 6,512 bytes including initialized data (508
bytes static RAM, excluding stack), and host C protocol controls. These
checks do not establish a physical BER or make A1 fabrication-ready.
The [offline closeout](../docs/verification/target-a-offline-closeout.md)
and [requirement traceability](../docs/verification/requirements-traceability.csv)
preserve the actual distinction between rules, requirement disposition,
physical validation and fabrication authority.

Recent regression work is tied to actual faults: duplicate YAML field
assumptions could be silently overwritten; duplicate sweep coordinates
could be counted as distinct cases; filename order could change a
legacy comparison's selected pair; a normalized aggregate could round
into a false throughput deficit; a smaller second scenario roster
could leave an old optical JSON and break-even summary in the results
directory. The corrections are separated from the frozen model and
linked in the retained PR index.

## Manuscript development and publication work

All manuscript documents and editorial correspondence remain private.
A format trial, a review delivery, an eligibility inquiry and formal
submission are different milestones. None of the versions in this
chronology was submitted to a journal.

| Date (IST) | Review milestone | Evidence boundary |
| --- | --- | --- |
| 8 Dec, 12:31-12:33 | First HBRP, ETRI and JCIS layout trials; recovered official ETRI Word manuscript and title-page templates | 20 hypothetical cases replayed. ETRI LaTeX source not compiled. Trial layouts do not imply an eligible or approved venue. |
| 8 Dec, 12:44 | Five-page manuscript expansion guided by the structure of a prior paper, with related-work table, architecture figure, replay setup and two baselines | Private review, not copied results or measured OMA hardware. |
| 9 Dec, 14:10 | Seven-page simulation/methods revision with two controls and published baseline context | No hardware claim. |
| 9 Dec, 15:25 | Full 12-page master, complete 20-case results table, three sensitivity analyses and proposed Gigabit test | Word/PDF and reproducibility package. |
| 9 Dec, 15:53 | Separate nine-page official ETRI two-column review format | Unchanged 12-page master; no results cut. |
| 11 Dec, 15:06 | Consolidated 13-page master and replay package; checked original 20 cases and stress test | Approximately 25.96 cm is modeled loss-limit reach, not the optical energy crossover. |
| 18 Dec, 21:53 and 21:56 | 13-page pilot methods revision; timing-bias figure and decision-based bench checklist; corrected Figure 1 endpoint power boundary in replacement copies | Both link endpoints counted, electrical hosts excluded. Original 20 cases unchanged; hardware test unrun. |
| 19 Dec, 10:24 | 13-page bench revision with delivered traffic per direction, reliability interpretation and screen-reader descriptions for five figures | No changed model outputs or drawings. |
| 20 Dec, 10:36 | 13-page literature revision adding a [published comparison](https://doi.org/10.1145/3730567.3732920) and clarifying per-bit versus total power | The literature is not a measured OMA result. |
| 20 Dec, 15:43 | 13-page evidence revision; contribution framed as ranking matched service when evidence supports it, otherwise withholding; pacing, meter ranges and drift improved | Simulation outputs unchanged; no measured link. |
| 22 Dec | Independently replayed 20-case simulation study, 13-page master and private replay package | Conditional numerical evidence from frozen revision and original data, no physical trial. |
| 24 Dec | Private author-review draft, 14-page monochrome revision and named author-review variant | 14 tables, five figures, 22 references. Bounded similarity review is not a formal below-5% checker result. |
| 26 Dec | Official IJECBE and Acta Polytechnica Word templates checked and private format trials created (20 and 15 pages respectively) | No backup eligibility inquiry sent and no submission. Named 14-page master unchanged. |

## Editorial correspondence and fee-free publication plan

| Date/time (IST) | Action | Status at the verified cutoff |
| --- | --- | --- |
| 24 Dec, 12:03 | Journal of Applied Engineering Design and Simulation (JAEDS) editorial office eligibility inquiry | Permanent delivery error (550 5.1.1); not a rejection of a paper. |
| 24 Dec, 12:45 | Resent same inquiry to publicly listed Chief Editor, Prof. Dr. Wan Ahmad Najmi bin Wan Mohamed | No manuscript attachment, no formal submission. |
| 25 Dec, 13:25 | Targeted mailbox review | No reply or alternate delivery error at that check. |
| 26 Dec, 13:25 | Targeted mailbox review | No reply or alternate delivery error at that check. |
| 26 Dec | Prepared conditional backup venue format trials and unsent inquiries | No backup contact. |

The subject was "Submission eligibility for an engineering simulation study".
The inquiry requested confirmation of the current Word format, disclosed
generative-AI assistance with technical analysis, coding and drafting,
separately hosted All Rights Reserved software/replay artifacts, and whether
author charges apply. The [JAEDS editorial team](https://jaeds.uitm.edu.my/index.php/jaeds/about/editorialTeam)
identifies the recipient. Fee-free publication and free reader access are
requirements. Reserve venues [IJECBE](https://ijecbe.ui.ac.id/go/editorial-policies)
and [Acta Polytechnica](https://ojs.cvut.cz/ojs/index.php/ap/about) remain
conditional on scope, rights, author review, disclosure and template
eligibility. If JAEDS remains silent, one final eligibility follow-up and
reserve inquiry may be considered separately; silence is not rejection.
No simultaneous manuscript submissions or new external contact is authorized
by this history.

The publication goal requires original informative figures and tables and
a similarity score below 5%. The bounded check did not establish a formal institutional
similarity percentage. Author contribution details, independent author review,
AI disclosure, venue-specific rights/anonymity requirements and formal
originality evidence are publication gates. No acceptance, published paper
or DOI exists at the cutoff. Peer review and DOI assignment depend on the
journal and cannot be scheduled as a guaranteed result.

The public record contains no unpublished distinctive title, manuscript text
or author-private review files, raw correspondence, mailbox addresses,
private document links, or identifying author metadata that would further
compromise blind review. This is an eligibility status and research history,
not an authorization to publish the private draft.

## Open research gates

- Perform physical Target A rail, optical-window, link and firmware tests
  only after a qualified circuit and supervised equipment are available.
- Establish same-medium Gigabit repeatability before comparing the two
  implementations under matched measured service and aggregate switch energy.
- Verify actual CM5 carrier fit and optical integration; CAD and printable
  fit gauges alone do not constitute board manufacturing data.
- Complete author review, venue-specific disclosure, rights and originality
  checks before any eligible journal submission.

## 27 December 2026 - morning technical follow-up

The pre-update cutoff is the [main revision at 04:06:12 IST](https://github.com/KADHIRAVANEG/OMA/commit/c6bb0c2fd2371d14ac915989a90a618bdcd3b67f).
The [retained index continuation](merged-pr-index.md#27-december-2026-morning-continuation)
records three additional merged PRs since the previous cutoff (one history
documentation change and two technical research changes). The cumulative
count is 592 retained non-merge commits and 171 merged PR records.
The latest 1,252 Python tests passed. Both exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52018682375)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52018682351)
workflows passed for the last technical change.

| Time (IST) | Verified change | Boundary |
| --- | --- | --- |
| 00:10 | [#178](https://github.com/KADHIRAVANEG/OMA/pull/178): expanded the project, manuscript and publication history at the end-of-26-December cutoff. | Documentation, not a physical experiment. |
| 02:06 | [#179](https://github.com/KADHIRAVANEG/OMA/pull/179): disclose exact rational utilization endpoints when a display value rounds away the true bound. | An invented near-full-load corner gave an apparently empty interval with a strict point verdict. Exact fraction fields restore interpretation; no hardware precision or changed original benchmark. The one-factor optical idle control gained an exact 31/65 upper endpoint in 12 rows, with all original numbers and classifications unchanged. |
| 04:06 | [#180](https://github.com/KADHIRAVANEG/OMA/pull/180): independently check every absolute model quantity and strict domain in the 20-case study and two 20-case controls. | 60 modeled rows, 128 joint endpoint selections per medium per row (15,360 evaluations). The separate exact-rational reference detects intentionally altered serialization, withheld service and energy-unit outputs. No physical observations or calibration. |

**Replay provenance correction, 27 December IST.** The earlier history row omitted
one character from the frozen commit ID. The correct full revision is
[`dfbfe32279bd1643ac700276a01b465bbdccfe41`](https://github.com/KADHIRAVANEG/OMA/commit/dfbfe32279bd1643ac700276a01b465bbdccfe41).
Both that historical revision and the current technical cutoff have the
identical [benchmark input blob](https://github.com/KADHIRAVANEG/OMA/blob/dfbfe32279bd1643ac700276a01b465bbdccfe41/benchmarks/matched-link-hypothetical.json)
`35417fad9b88fba92c80c57ccf2f41aa85cf5bef`. A fresh detached historical
checkout replayed the original model and reproduced the exact recorded
report digest
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
The correction changes the history reference only, not the model input,
report, study findings or historical publication status.

No later mailbox observation or manuscript submission is claimed at this
technical cutoff. The manuscript checkpoint and new editorial status will
be dated separately when verified.

## 27 December 2026 - author review and research evidence checkpoint

The technical cutoff is the [10:06:48 IST main revision](https://github.com/KADHIRAVANEG/OMA/commit/f657108a491450cdc8a21f139e99f9b9752b2067),
with 595 retained non-merge commits and 174 merged PR records. The
[late-morning index](merged-pr-index.md#27-december-2026-late-morning-continuation)
preserves the three changes since the 04:06 cutoff. At the latest
technical change, 1,257 tests and the exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52057378459)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52057378524)
checks passed.

| Time (IST) | Evidence and change | Interpretation |
| --- | --- | --- |
| 06:01 | [#181](https://github.com/KADHIRAVANEG/OMA/pull/181) - independently reproduce the corrected historical commit's report digest. | Historical and current input bytes agree; no revision of the original 20 cases. |
| 08:08 | [#182](https://github.com/KADHIRAVANEG/OMA/pull/182) - [equal shared-power sensitivity](../docs/research/matched-link-controls.md). | Adding an equal hypothetical 0.40 W system load leaves the absolute difference unchanged but raises the modeled guaranteed 10% optical-saving threshold from 73.75% to 86.25% utilization. No measured board-level energy claim. |
| 10:06 | [#183](https://github.com/KADHIRAVANEG/OMA/pull/183) - [parallel optical route evidence](../docs/research/optical-dynamic-route-evidence.md). | Published optical research motivates independent neighboring-path controls. A synthetic 1% power leakage example permits a coherent normalized range of 0.81 to 1.21; isolated-route qualification cannot establish a multi-route error rate. |

### Manuscript and journal checkpoint

- 10:19 IST: delivered the revised private author-review manuscript, 15 A4
  pages, 14 tables, five monochrome figures and 26 references, with the
  independently checked control study and explicit limitations. The
  original 20-case output digest above is unchanged.
- 10:32-10:34 IST: the sole author completed review and confirmed the
  factual author declarations. The separate disclosure covers actual
  generative-AI assistance; no AI tool is attributed authorship.
- 10:40 IST: targeted review of the JAEDS Chief Editor correspondence
  showed no new reply or delivery error after the 24 December resend.
- 10:46 IST: following approval, a separate eligibility inquiry was sent
  to the IJECBE Chief Editor and verified in Sent. It asks about current
  format, fee-free publication, full AI disclosure and reviewer-only
  replay access under the existing research software license.
  No manuscript or private artifact was attached. Both inquiries are
  monitored for replies; neither is a journal submission.

The new checkpoint completes author review but not venue clearance, formal
similarity verification or submission. No DOI or acceptance is claimed.
The two eligibility inquiries do not constitute simultaneous manuscript
submissions. All numerical evidence described here is either explicitly
modeled, independently replayed from declared inputs, or attributed to
published sources. OMA hardware validation remains future work; no lab
access or physical result is assumed.

## 27 December 2026 - evening evidence and mechanical checkpoint

The [22:09:06 IST cutoff](https://github.com/KADHIRAVANEG/OMA/commit/1592f4f8b728692971e3499cb0dc1bf5991fb7b2)
contains the 24 retained non-merge commits published on 27 December (including
the history checkpoints), 613 total retained non-merge commits and 192 merged
PR records. The [end-of-day index](merged-pr-index.md#27-december-2026-end-of-day-continuation)
records all 18 PRs since the 10:06 cutoff, with exact revisions and merge
times. Both final exact-head [Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52138676932)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52138676963)
workflows passed; 1,310 local Python tests passed.

| Verified changes | Research value and limit |
| --- | --- |
| [#184](https://github.com/KADHIRAVANEG/OMA/pull/184) | Preserved the author-review and journal eligibility checkpoint above; private manuscript and correspondence remained private. |
| [#185](https://github.com/KADHIRAVANEG/OMA/pull/185), [#186](https://github.com/KADHIRAVANEG/OMA/pull/186) | CM5 module connector stack/vertical clearance and USB-C mating reference reviewed. Nominal connector identity is not an installed fit observation. |
| [#187](https://github.com/KADHIRAVANEG/OMA/pull/187), [#190](https://github.com/KADHIRAVANEG/OMA/pull/190), [#191](https://github.com/KADHIRAVANEG/OMA/pull/191) | Fail closed on incomplete native report scope, incompatible optical verdict inputs and missing traceability requirements. Existing A0 failure and fabrication block remain. |
| [#188](https://github.com/KADHIRAVANEG/OMA/pull/188), [#189](https://github.com/KADHIRAVANEG/OMA/pull/189), [#193](https://github.com/KADHIRAVANEG/OMA/pull/193) | Separate CM5 normal/recovery power, supported Gen 2 x1 host bridge service and thermal boundaries from the Gigabit pilot and the hypothetical 32 Gb/s directional matched link. No powered assembly or bridge qualification. |
| [#192](https://github.com/KADHIRAVANEG/OMA/pull/192), [#197](https://github.com/KADHIRAVANEG/OMA/pull/197) | Reject receiver counter combinations inconsistent with qualified payloads or the parser's sequence bounds. Native software controls, not physical BER evidence. |
| [#194](https://github.com/KADHIRAVANEG/OMA/pull/194), [#195](https://github.com/KADHIRAVANEG/OMA/pull/195), [#196](https://github.com/KADHIRAVANEG/OMA/pull/196) | Source-verified AArch64 socket ABI fallback, four actual isolated local Linux x64 queue-timing acquisitions and stricter probe chronology. In three paused-reader controls seven intact records and 93 missing corresponded to a live count of 93 and a subsequent marker of 93. These are two observation times of the same socket counter, not independent loss instruments or real CM5, copper or optical measurements. |
| [#198](https://github.com/KADHIRAVANEG/OMA/pull/198), [#199](https://github.com/KADHIRAVANEG/OMA/pull/199) | Native Windows source-only replay matched the frozen JSON and CSV hashes; six raw checkout blobs verified. This is portable review evidence for the specific benchmark, not full Windows toolchain qualification. |
| [#200](https://github.com/KADHIRAVANEG/OMA/pull/200), [#201](https://github.com/KADHIRAVANEG/OMA/pull/201) | Separate local round-plug passage from admissible lateral clearance; build a four-hole 44 x 12 x 1.6 mm print-only coupon in Blender. The [operator guide](../docs/mechanical/CM5-HOLE-COUPON.md) and [STL](../cad/cm5-fit/oma-cm5-hole-coupon.stl) are available. The Blender-generated 40,284-byte mesh reproduced exactly, with four openings on both faces. No actual print, case fit or PCB manufacturing result; the original fit plate remains unchanged. |

The original frozen JSON study hash remains
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
The coupon STL has SHA-256
`8c40b9fa98750f44e0216bd8e420fdf66dff8883d6b21dce95144086ab03ecdb`;
its digitized geometry is not a measured printing tolerance.

The latest verified mailbox check on 27 December at 13:25 IST found no new
reply or delivery failure for either the JAEDS or the IJECBE eligibility
inquiry. No author-private draft changes, manuscript submission, acceptance,
formal similarity verification or DOI are claimed at this technical cutoff.
The 15-page reviewed manuscript and venue-gate status remain as documented
above. Physical prototyping remains future work.

## 28 December 2026 midday evidence checkpoint

The [12:50:02 IST cutoff](https://github.com/KADHIRAVANEG/OMA/commit/7f7f7d3edcee5dd07e091cbc9e668424420af76b)
contains 14 retained non-merge commits on 28 December across 13 PRs,
627 retained non-merge commits in total and 205 merged PR records. The
[midday index](merged-pr-index.md#28-december-2026-midday-continuation)
records the exact main revisions. The final exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52246332782)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52246332836)
checks succeeded; 1,393 local Python tests passed.

| Verified changes | Research value and limit |
| --- | --- |
| [#202](https://github.com/KADHIRAVANEG/OMA/pull/202) | Preserved the previous day's closing evidence and reproducibility checkpoint. |
| [#203](https://github.com/KADHIRAVANEG/OMA/pull/203) | Created a reproducible blank [four-post fit record](../docs/mechanical/OMA-CM5-R2-FIT-RECORD.pdf); measurements and uncertainties are unfilled until an operator records them. |
| [#204](https://github.com/KADHIRAVANEG/OMA/pull/204), [#205](https://github.com/KADHIRAVANEG/OMA/pull/205) | Distinguished [CM5 M.2 retention references](../docs/mechanical/CM5-M2-RETENTION.md) from chassis mounting, and bounded the [local power rail](../docs/interfaces/CM5-M2-POWER-BOUNDARY.md) from the pinned carrier archive and component specifications. No installed clearance, measured supply margin or qualified expansion card current. |
| [#206](https://github.com/KADHIRAVANEG/OMA/pull/206), [#213](https://github.com/KADHIRAVANEG/OMA/pull/213) | Screened the [Gigabit SFP Ethernet endpoint candidate](../docs/interfaces/CM5-SFP-ENDPOINT-CANDIDATE.md) against vendor specifications and Linux driver source. Independent expected module identity, checksums and stable before/after bytes are separate from a received numeric diagnostic. No deployed driver, authenticated module identity or physical data-path qualification. |
| [#207](https://github.com/KADHIRAVANEG/OMA/pull/207) | Rebuilt the original fit gauge in Blender 4.3.2 byte-for-byte; two commits reject local face reversal and globally inverted mesh shells. The original gauge and four-hole coupon STL are unchanged. Digital topology and volume are not physical fit or print results. |
| [#208](https://github.com/KADHIRAVANEG/OMA/pull/208), [#209](https://github.com/KADHIRAVANEG/OMA/pull/209), [#210](https://github.com/KADHIRAVANEG/OMA/pull/210), [#214](https://github.com/KADHIRAVANEG/OMA/pull/214) | Established [known framing reference controls](../docs/research/link-framing-reference.md) for byte counts, lost separators, independent checksums and bounded incremental marker segmentation. 167,964 finite partition controls tested in #214; these are in-memory byte fixtures rather than a selected protocol, security guarantee or networking measurement. |
| [#211](https://github.com/KADHIRAVANEG/OMA/pull/211) | Preserved the [project documentation index](../docs/README.md), research and mechanical indexes and existing printable PDF blobs. |
| [#212](https://github.com/KADHIRAVANEG/OMA/pull/212) | Checked committed blueprint page-one vector scale, 160 x 90 mm outline, eight 2.7 mm holes and 50 mm square against digital references. The 0.001 mm vector tolerance does not specify printer or fabrication accuracy. |

### Superseded pull requests

With maintainer approval, [#5](https://github.com/KADHIRAVANEG/OMA/pull/5),
[#8](https://github.com/KADHIRAVANEG/OMA/pull/8) and
[#9](https://github.com/KADHIRAVANEG/OMA/pull/9) were closed unmerged after
the useful documentation was preserved. #5 was superseded by separate
website development; there was no website change. The printable blueprint
from #8 and the selected Light Key branding from #9 were already present
on main. The three source branch references were retained, not deleted.
These closures are not added to the merge or retained-commit totals.

### Publication status

The 13:25 IST targeted mailbox check found no new reply or delivery
failure from either journal's Chief Editor after the previously recorded
eligibility inquiries. The reviewed 15-page simulation manuscript is
unchanged. Journal selection and submission remain pending; no acceptance
or DOI is claimed. Publication correspondence and the author-private draft
remain separate from the public technical record.

The original frozen JSON digest remains
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
No physical measurement, lab access, PCB fabrication, hardware acceptance,
or physical print fit is inferred from this checkpoint.

## 28 December 2026 evening evidence checkpoint

The [20:07:20 IST cutoff](https://github.com/KADHIRAVANEG/OMA/commit/76101572823e37522c04e408590970fe49e80aee)
contains 22 retained non-merge commits on 28 December: 14 at the midday
cutoff and eight afterward, including its history checkpoint PR. The
[evening PR index](merged-pr-index.md#28-december-2026-evening-continuation)
records the seven additional PRs and exact main revisions. Both final
exact-head [Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52315411727)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52315411721)
workflows succeeded; 1,514 Python tests passed in the hosted 3.12 job.

| Verified changes | Research value and limit |
| --- | --- |
| [#215](https://github.com/KADHIRAVANEG/OMA/pull/215) | Preserved the midday evidence checkpoint and prior closure distinction. |
| [#216](https://github.com/KADHIRAVANEG/OMA/pull/216) | Implemented the reviewed [OMA Link P1](../docs/research/oma-link-p1.md) offline profile: versioned records, bounded COBS framing with CRC-32, and independent payload receipts. 320 independently encoded records. This is not a hardware interface or network standard. |
| [#217](https://github.com/KADHIRAVANEG/OMA/pull/217) | Independently decoded P1 and reproduced [matched framing byte costs](../docs/research/oma-link-p1-framing-replay.md). For the 320 declared cases, P1 uses 16,480 octets versus 17,211 for minimum HDLC-like quoting and 25,850 for all-low-32 quoting, with 10,400 independent useful payload octets. P1 is shorter/equal/longer than minimum quoting in 61/27/232 cases; aggregate savings are workload-specific, not measured rate. All 648 single interior bit changes in one control were rejected. |
| [#218](https://github.com/KADHIRAVANEG/OMA/pull/218), [#219](https://github.com/KADHIRAVANEG/OMA/pull/219) | Strengthened [CM5 paper-template verification](../docs/mechanical/README.md): page-tree viewport and clipping rejection, followed by an operator check for skew that preserves both 50 mm side lengths. The synthetic 0.1-degree affine skew makes the stock-post diagonals 139.830 and 139.621 mm despite nominal side lengths. Measurement uncertainty controls interpretation; the PDF/STL remain unchanged and no real print or fit is claimed. |
| [#220](https://github.com/KADHIRAVANEG/OMA/pull/220) | Implemented the reviewed [OMA Fabric F1](../docs/research/oma-fabric-f1.md) application overlay reference with a bounded 10-octet header, two deterministic endpoints and independent exact receipts. 128 matched cases produce 11,008 application octets in both arms; 11,264 split-read and 34 mixed-stream controls, five unsigned ID literals. No network I/O or timing claim; same byte count does not prove equal latency. |
| [#221](https://github.com/KADHIRAVANEG/OMA/pull/221) | Reproduced false acceptance of an unsupported selector in a declared roster. Fixed the independent allowed selector/tag domain; all 131,072 selector/tag combinations exercised. This does not authenticate endpoints or establish transport security. |

The frozen matched-link study output remains
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
P1 and F1 are distinct experiments, separate from the frozen 32 Gb/s
simulation, the low-rate Target A diagnostic and the physical optical
fabric. No laboratory measurements, physical print, functional PCB,
protocol standardization or manufactured prototype is claimed.

The most recent targeted journal correspondence check recorded today
remains the 13:25 IST check above. The reviewed manuscript is unchanged;
venue eligibility, submission and DOI remain unconfirmed. Private author
material, manuscript and correspondence are not replicated in this history.

## 29-30 December 2026 technical evidence checkpoint

The [30 December 14:09:49 IST cutoff](https://github.com/KADHIRAVANEG/OMA/commit/a81c108bee841600e60cb0b27d29ce1da6962de4)
contains seven additional merged PRs after the previous technical
cutoff, including its history checkpoint. The
[continuation index](merged-pr-index.md#29-30-december-2026-continuation)
records individual commit times and merge revisions. At this cutoff
there are 642 retained non-merge commits, 228 first-parent entries and
219 merged PR records, of which 214 have explicit merge messages and
five are earlier squash records. There were 23 retained non-merge
commits on 28 December, three on 29 December and three on 30 December
up to this cutoff; #225 was committed on 29 December but merged on 30
December. These are repository records, not experimental result counts.

Both final exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52713355333)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52713355352)
checks succeeded. The hosted Python 3.12 job passed 1,518 tests.

| Verified changes | Research value and limit |
| --- | --- |
| [#222](https://github.com/KADHIRAVANEG/OMA/pull/222) | Preserved the December 28 evening protocol, mechanical and reproducibility checkpoint. |
| [#223](https://github.com/KADHIRAVANEG/OMA/pull/223) | [P1 finite-stream fault localization](../docs/research/oma-link-p1.md#fault-localization-in-a-finite-record-stream): 189 deletion positions and 190 single-zero insertion positions tested against an independent four-record fixture. Two distinct double-boundary controls at 81/82 encoded octets separate the observed FCS rejection and scanner cap. No general fault tolerance or physical BER claim. |
| [#224](https://github.com/KADHIRAVANEG/OMA/pull/224) | [Target A native insertion sweep](../docs/verification/target-a-insertion-controls.md): 153,600 controls, independent CRC/PRBS encoder and byte-window oracle, zero failed controls under UBSan. Retained firmware behavior unchanged; the results do not measure physical errors or compare P1 rates. |
| [#225](https://github.com/KADHIRAVANEG/OMA/pull/225) | [F1 local receipt roster](../docs/research/oma-fabric-f1.md#matched-dispatch-and-acceptance): reproduced acceptance of mutable or shape-compatible objects and rejected nonvalidated record/roster inputs. No transport authentication or arbitrary-process-memory security claim. |
| [#226](https://github.com/KADHIRAVANEG/OMA/pull/226) | [CM5 M.2 lane map](../docs/interfaces/CM5-M2-LANE-MAP.md): native Revision 2 schematic and PCB agree on nine signal pairs; both data directions invert polarity within the pair, but the reference clock does not. Unresolved x2 catalog versus x1 controller card-width boundary; no card selection or compatibility proof. |
| [#227](https://github.com/KADHIRAVANEG/OMA/pull/227) | [CM5 external root-host evidence](../docs/interfaces/CM5-ROOT-HOST-EVIDENCE.md): eight pinned Linux files distinguish the external one-lane root from the internal RP1 root; source configuration, endpoint enumeration, driver and optical service are separate gates. The 20 ms declared regulator delay is not measured power-good or reset timing. |
| [#228](https://github.com/KADHIRAVANEG/OMA/pull/228) | [F1 offer-clock boundary](../docs/research/oma-fabric-f1.md#retain-the-time-before-admission): the constructed 128-offer trace preserves every receipt and final completion at 127.2 ms; a 20 ms stall gives 19.4 ms versus 0.2 ms p99 and 19 versus one late receipt depending on clock origin. It is a synthetic method control, not measured overlay latency. |

The original matched-link output remains byte-identical at SHA-256
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.
The hardware-evidence manifest is unchanged. The source and software
controls do not establish physical optical BER, a qualified external
adapter, PCB readiness, measured link energy, or a deployed overlay.

The targeted journal eligibility inquiries remain pending responses
at the latest verified 30 December 13:26 IST check. The reviewed
simulation manuscript remains unchanged and no submission, acceptance
or DOI is verified. Author-private material remains separate.

## 30-31 December 2026 clean integration checkpoint

The [31 December 02:11:22 IST cutoff](https://github.com/KADHIRAVANEG/OMA/commit/5a9cf7df1a86fccb3b0faedc9dc138f0ad15c0f9)
contains nine additional merged PRs and ten retained non-merge commits
since the preceding technical cutoff. The [continuation index](merged-pr-index.md#30-31-december-2026-integration-continuation)
links the exact merge and actual commit timestamps, including a necessary
formatting correction in #234. At this cutoff there are 652 retained
non-merge commits, 237 first-parent entries and 228 merged PR records.
The actual retained dates include 11 commits on 30 December (one
formatting correction) and two on 31 December so far.

| Verified changes | Research value and limit |
| --- | --- |
| [#229](https://github.com/KADHIRAVANEG/OMA/pull/229) | Preserved the previous protocol and carrier evidence cutoff. |
| [#230](https://github.com/KADHIRAVANEG/OMA/pull/230) | [F1 termination boundary](../docs/research/oma-fabric-f1.md#separate-transport-termination-from-an-accepted-result): source-backed library behavior and memory-only record controls separate complete receipts, an incomplete record and transport closure. No actual transport or selected network dependency. |
| [#231](https://github.com/KADHIRAVANEG/OMA/pull/231) | Fixed a rejected build-backend floor: setuptools 75.0.0 did not accept the project license metadata; 77.0.1 built both distributions. Independent no-dependency replay retains the frozen outputs and existing proprietary license and notice. |
| [#232](https://github.com/KADHIRAVANEG/OMA/pull/232) | [Target A SRAM audit](../docs/verification/target-a-sram-audit.md): an exact AVR build has 508 static bytes and a conditional 745-byte stack budget, leaving 6,939 of 8,192 bytes unallocated under the stated call-path and interrupt assumptions. No measured high-water mark or timing. |
| [#233](https://github.com/KADHIRAVANEG/OMA/pull/233) | [Offered-load cadence](../docs/verification/target-a-directional-exposure.md#offered-load-is-separate-from-successful-delivery): three synthetic schedules each deliver 7,205 exact frames, but extra idle lowers useful rate from 172,972.97 to 167,321.02 bit/s; equal total idle can also mask distinct maximum gaps. No observed firmware cadence or hardware timing. |
| [#234](https://github.com/KADHIRAVANEG/OMA/pull/234) | [Independent FPGA PRBS phase](../fpga/README.md#independent-receiver-phase-control): all 127 cyclic offsets, aligned pause, substitution and omitted-valid stimulus. Each nonzero phase gives 64 mismatches per 127 valid samples, versus one for a single aligned substitution. No synchronization recovery or physical BER. |
| [#235](https://github.com/KADHIRAVANEG/OMA/pull/235) | [STEP dimensional readback](../cad/README.md#step-interchange-readback): both native and regenerated 20-solid files pass bounds, volume and cylinder-axis checks. Actual STEP negatives with wrong assembly state and a 0.25 mm displaced PCB bore fail despite valid solid counts; bore shift preserves bounds and volume. Digital verification only. |
| [#236](https://github.com/KADHIRAVANEG/OMA/pull/236) | [GLB scale correction](../cad/README.md#glb-scale-correction-and-binary-readback): actual binary PCB positions previously encoded 80 x 50 x 1.6 m; corrected to 0.08 x 0.05 x 0.0016 m. All 20 named meshes in both exports verify; STEP/STL bytes unchanged. CAD axes retained, not a physical print or website change. |
| [#237](https://github.com/KADHIRAVANEG/OMA/pull/237) | [Shared local and hosted replay](../docs/verification/hardware-checks.md#shared-portable-replay-december-31): the actual disposable-checkout local runner completed KiCad, native firmware, AVR, FPGA, committed/regenerated CAD and 1,518 Python tests. Two independent 76,800-case insertion grids had zero failed controls; the prior unscaled GLB was rejected before regeneration. Recorded native reports remain unchanged. |

Both final exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52835234089)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52835233927)
checks succeeded. Local integration reported zero ERC, DRC, unconnected and
schematic-parity findings under its configured checks. Local ASan/UBSan
ran with leak detection disabled; native cross-compile and FPGA replay
do not establish physical operation. A fresh source, no-dependency wheel
and source distribution reproduced the same two frozen outputs:

| Output | SHA-256 |
| --- | --- |
| JSON | `9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c` |
| CSV | `fe2fe6369901fc717d24feabdda534f4f4f00dbfb284b46712b16dae4bae851e` |

This closes the planned offline integration/replay milestone at the
specified revision. It does not change the A-05 reference optical window
FAIL, requirement closure BLOCKED, physical validation NOT AVAILABLE
or fabrication NOT RELEASED verdicts. The 32 Gb/s study remains hypothetical.
The latest recorded journal check remains 30 December 13:26 IST; the
eligibility inquiries are awaiting replies and no new submission, acceptance
or DOI is verified. No private manuscript or correspondence is reproduced.

## 1 January 2027 roadmap evidence audit

The [31 December 20:27:20 IST technical cutoff](https://github.com/KADHIRAVANEG/OMA/commit/aacd59a148a603656a3d66c6b45b91c6f310826d)
contains ten additional merged PRs since the integration checkpoint.
See the [continuation index](merged-pr-index.md#31-december-2026-final-audit-continuation)
for exact revisions and committer times. Both exact-head
[Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52985725847) and
[Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52985725795) checks succeeded.

| Verified changes | Research value and limit |
| --- | --- |
| [#238](https://github.com/KADHIRAVANEG/OMA/pull/238) | Updated the public integration checkpoint and roadmap status with exact evidence links. |
| [#239](https://github.com/KADHIRAVANEG/OMA/pull/239) | [Directional settling control](../docs/research/pilot-transition-history.md#balanced-switch-counts-can-still-conceal-directional-residuals): balanced switch counts do not cancel direction-specific residuals. Constructed +10 mW observation is consistent with a -20 mW settled contrast; no measured settling time. |
| [#240](https://github.com/KADHIRAVANEG/OMA/pull/240) | [Evidence matrix](../docs/verification/milestone-status.md) distinguishes failed, calculated and still-open acceptance evidence; no physical requirement promoted. |
| [#241](https://github.com/KADHIRAVANEG/OMA/pull/241) | [Shakedown window budget](../docs/research/pilot-bench-readiness.md#reserve-the-shakedown-window-budget): minimum eight nonoverlapping windows for one medium covering linked idle and one qualified load, or sixteen for both media, separate from the later matched comparison. No actual bench session. |
| [#242](https://github.com/KADHIRAVANEG/OMA/pull/242) | [Meter increment screen](../docs/research/pilot-meter-display-export.md#screen-the-available-bench-slot): finite endpoint rounding can make a proposed bench slot too short for an illustrative 25 mW resolution goal. Not a selected meter or calibration. |
| [#243](https://github.com/KADHIRAVANEG/OMA/pull/243) | [PW3335 export example](../docs/research/pilot-meter-display-export.md#conditional-export-example-hioki-pw3335): separates programmed time, elapsed time, raw status and scaling. Candidate only; no instrument data collected. |
| [#244](https://github.com/KADHIRAVANEG/OMA/pull/244) | [Power-scope comparison](../docs/research/contribution-discriminator.md): published 56 Gb/s transmitter subtotal gives approximately 9.11 pJ per raw bit, excluding the receiver and laser; not a matched whole-link benchmark. |
| [#245](https://github.com/KADHIRAVANEG/OMA/pull/245) | [Temperature-specific exposure](../docs/research/board-optics-evidence-boundaries.md#temperature-specific-coupling-and-error-exposure): published temperature-range results cannot replace per-condition bit/error exposure. Constructed unequal exposures illustrate why pooling can conceal a weak condition. |
| [#246](https://github.com/KADHIRAVANEG/OMA/pull/246) | [Serial dependence](../docs/research/paired-link-measurements.md#dense-meter-readings-are-not-independent-trials): stationary synthetic examples show how repeated readings can understate uncertainty when correlated. No actual meter correlation estimated. |
| [#247](https://github.com/KADHIRAVANEG/OMA/pull/247) | [Inactive optical module population](../docs/research/pilot-physical-path.md#freeze-inactive-module-population): seated but idle modules affect the measured system boundary; TX bias current is not whole-module supply current. No module power was measured. |

### Roadmap outcome at the audit cutoff

| Phase | Completed items | Evidence boundary |
| --- | ---: | --- |
| 0 - Research foundation | 5/5 | Structure, assumptions, bibliography, system model and disclosed boundaries |
| 1 - Architecture modeling | 5/5 | Executable model and reproducible tests |
| 2 - Comparative analysis | 5/5 | Assumption-bounded link and feasibility comparison |
| 3 - Experimental prototype | 1/5 | Controlled experiment designed; not run on physical hardware |
| 4 - Optical PCB research | 1/5 | Conceptual layer model; no qualified waveguide process or fabrication |
| 5 - System integration | 2/5 | Multi-endpoint conceptual model and system architecture; no deployed protocol or board |

19 of 30 roadmap deliverables are checked at their declared evidence level,
not 63 percent of a physical motherboard. The controlled next experiment
is a same-medium reconnect and repeatability shakedown on actual permitted
equipment, before the matched copper/fiber comparison. Physical testing,
qualification, manufacturing and full-board integration remain separate
future gates.

The fresh checkout reproduces the frozen 20-case JSON and CSV hashes
recorded in the preceding checkpoint. The hardware evidence manifest
verifies without modifying its contents. The fresh Python test suite passed 1,518 tests in 78.94 seconds.
The December 31 full integration replay remains the separate native
firmware, FPGA, CAD and package check; no physical performance claim
follows from either run.

Across 23-31 December inclusive, the repository retained 194 non-merge
commits, including corrections and history records. Twelve were committed
on 31 December. At this technical cutoff the full repository has 662
retained non-merge commits and 238 merged PR records. This is a dated
interim count rather than an assertion that every commit is a distinct
scientific experiment. It excludes this audit's own later merge and
any subsequent January 1 work.

The approved 15-page simulation manuscript remains private and unchanged.
The 31 December 13:25 IST journal check found no response to the pending
eligibility inquiries; no submission, acceptance or DOI is verified.
The paper remains simulation-only. No private manuscript, author
correspondence, or editor contact details are reproduced here.

## 1 January 2027 roadmap handoff

The [19:28:29 IST technical cutoff](https://github.com/KADHIRAVANEG/OMA/commit/007c936564e15ac468ffd5e7c694138c79347998)
retains the 19/30 evidence-level roadmap snapshot above. The
[continuation index](merged-pr-index.md#1-january-2027-roadmap-handoff-continuation)
records four additional PRs since the 31 December technical cutoff.

| Verified change | Scope and outcome |
| --- | --- |
| [#248](https://github.com/KADHIRAVANEG/OMA/pull/248) | Reviewed all 30 roadmap items against actual evidence; distinguished complete software/model deliverables from open physical gates. Fresh 1,518-test replay and frozen output hashes verified. |
| [#249](https://github.com/KADHIRAVANEG/OMA/pull/249) | [Forwarding-path attribution](../docs/research/pilot-physical-path.md#separate-module-population-from-forwarding-path): identical host receipts alone cannot distinguish the selected optical/copper forwarding path. Retain the actual path and inactive module state; no switch data collected. |
| [#250](https://github.com/KADHIRAVANEG/OMA/pull/250) | [Scoped switch diagnostics](../docs/research/pilot-counter-evidence.md#conditional-switch-rmon-evidence): documented RMON frame-length categories show why a zero CRC Align Errors change alone is insufficient. No physical error-rate claim. |
| [#251](https://github.com/KADHIRAVANEG/OMA/pull/251) | [Capture file-size ceiling](../docs/research/pilot-capture-storage.md#check-the-per-file-ceiling-as-well-as-free-space): total free space does not establish per-file feasibility. An illustrative full-payload file needs 3 GB binary or 6 GB ASCII hex for 30 s at 800 Mb/s in one direction. No storage or throughput measurement. |

Both exact-head [Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/53148051567)
and [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/53148051561)
checks passed on the last technical PR. The earlier native integration
replay, 1,518-test suite, original 20-case model outputs and hardware
evidence manifest retain their respective declared scope. None establishes
physical performance.

The 23 December to 1 January roadmap retained 198 non-merge commits at
this cutoff (194 through 31 December; four on 1 January). The repository
totals are 666 retained non-merge commits and 242 merged PR records,
including corrections and documentation. These are repository counts,
not counts of independent research findings. The handoff record itself
and any later work are excluded from this exact cutoff.

### Next evidence gates

| Workstream | Evidence needed before advancing |
| --- | --- |
| Matched-link model | Keep frozen model and software checks reproducible; use measured endpoint or link parameters only after their scope and uncertainty are documented. |
| Gigabit experiment | Confirm permitted equipment, capture/meter readiness and the [operator run card](../docs/research/pilot-operator-run-card.md). Complete the same-medium reconnect shakedown before matched copper/fiber measurements; withhold ranking if service or energy uncertainty fails its declared criterion. |
| Target A | [Hardware checks](../docs/verification/hardware-checks.md) and [A1 review](../docs/architecture/target-a-a1-interface-review.md) retain the optical window FAIL and separate electrical/optical gates. No fabrication release or supervised hardware result yet. |
| Carrier and PCB | [Mechanical interchange](../cad/README.md#step-interchange-readback) is verified digitally; supplier process, actual fit and physical link qualification still need evidence. |
| OMA Link P1 and OMA Fabric F1 | [P1](../docs/research/oma-link-p1.md) and [F1](../docs/research/oma-fabric-f1.md) are offline experimental profiles, not physical interfaces or a new Internet standard. Future transport and hardware integration require separate qualification. |
| Publication | Private approved 15-page simulation manuscript remains prepared, not submitted. The 1 January 13:25 IST mailbox check found no response to the pending eligibility inquiries. Journal-specific eligibility and reviewer-material permissions remain unresolved; no DOI or acceptance verified. |

The offline roadmap review is complete at the stated evidence level.
No physical test has been reported, the 32 Gb/s findings remain explicitly
hypothetical, and publication remains pending. Do not infer a functioning
optical motherboard or advance a physical requirement simply because
a software check passed.

## Maintaining the history

Keep dated, verified entries in this folder as work proceeds. Keep important
research methods, source evidence, interfaces and specifications in docs/.
Use PRs and exact evidence links, label the tested scope of each result,
and preserve prior cutoffs rather than rewriting them as current results.
The [GitHub Actions history](https://github.com/KADHIRAVANEG/OMA/actions)
and [merged PR list](https://github.com/KADHIRAVANEG/OMA/pulls?q=is%3Apr+is%3Amerged)
remain authoritative live records. Do not duplicate the confidential
manuscript or author material in this public history.
