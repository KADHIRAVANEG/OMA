# OMA - Optical Motherboard Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/branding/light-key/oma-light-key-dark.svg">
  <img alt="OMA: Optical Motherboard Architecture" src="docs/branding/light-key/oma-light-key.svg" width="430">
</picture>

[Visit the OMA research showcase](https://oma-research.vercel.app/)

[Official Light Key branding](docs/branding/light-key/README.md)

**An independent research initiative toward optical-first computer motherboard communication.**

**Project Status:** Phase 2 simulation study complete; Phase 3 experimental preparation<br>
**Version:** 0.1.0 - Research Foundation  
**Repository Visibility:** Public  
**Usage Rights:** All Rights Reserved  
**Research Domain:** Computer Architecture, Silicon Photonics, Optical Interconnects, Hardware Systems

[Project documentation](docs/README.md) | [Research evidence and replay command](#12-current-project-status) | [Development roadmap](#11-development-roadmap)

## OMA communication research - protocol and layer

| Research component | Purpose | Current evidence |
| --- | --- | --- |
| **[OMA Link (P1)](docs/research/oma-link-p1.md)** | Experimental local data-link protocol between controlled endpoints. | Bounded offline reference: versioned records, CRC-32, COBS framing and independent exact-payload acceptance. |
| **[OMA Fabric (F1)](docs/research/oma-fabric-f1.md)** | Experimental application communication overlay above existing reliable transports. | Bounded offline matched-dispatch reference and exact-response acceptance; no deployed overlay or Internet standard. |

OMA Link and OMA Fabric are separate from the physical Optical Communication
Fabric (OCF) subsystem and the 32 Gb/s simulation. Neither implies hardware
compatibility, real network performance, or replacement of IP.

---

## 1. Overview

OMA (Optical Motherboard Architecture) is a proposed computing hardware architecture that investigates using optical communication for selected high-bandwidth motherboard data paths while retaining electrical interfaces where appropriate.

Modern motherboards rely on conductive traces to transfer electrical signals between processors, memory controllers, chipsets, expansion interfaces, and other electronic components.

Although electrical interconnects are mature, reliable, and highly optimized, increasing data rates introduce challenges related to signal attenuation, crosstalk, equalization, power consumption, and routing complexity.

OMA investigates whether optical interconnect technologies can address selected limitations through an optical-first motherboard design.

The objective is not to eliminate all electrical circuitry. Instead, OMA proposes a hybrid architecture in which optical communication is prioritized for suitable high-bandwidth data pathways while electrical circuitry remains responsible for computation, power delivery, local control, and interfaces where copper is more effective.

## 2. Vision

**To investigate a scalable optical-first motherboard architecture that enables high-bandwidth, reliable, and energy-conscious communication between computing components.**

OMA aims to explore future computer systems in which optical communication is considered at the motherboard architecture level rather than exclusively as an external networking technology.

## 3. Problem Statement

As computing systems become increasingly data-intensive, motherboard interconnect design faces several engineering challenges:

- High-frequency electrical signal attenuation
- Crosstalk and electromagnetic interference
- Signal integrity and equalization requirements
- High-speed PCB routing constraints
- Increasing data movement demands
- Power and thermal constraints
- Scaling interconnect bandwidth across computing components

Optical interconnects may offer advantages for selected communication distances, bandwidth requirements, and system topologies.

However, optical systems also introduce challenges, including electro-optical conversion overhead, coupling loss, laser power, thermal sensitivity, manufacturing complexity, and cost.

OMA will evaluate these trade-offs rather than assume that optical communication is always superior.

## 4. Research Objectives

1. Design a conceptual optical-first motherboard architecture.
2. Identify which electrical signal pathways could feasibly be replaced with optical links.
3. Develop a hybrid electro-optical communication model.
4. Investigate optical waveguide integration into PCB structures.
5. Study optical transmitter and receiver requirements.
6. Evaluate wavelength-division multiplexing for motherboard interconnects.
7. Compare electrical and optical links using consistent performance metrics.
8. Investigate compatibility with existing computer communication protocols.
9. Develop simulations and reproducible research benchmarks.
10. Establish the feasibility of future hardware prototypes.

## 5. Proposed Architecture

OMA is organized around six conceptual subsystems.

### 5.1 Optical Communication Fabric (OCF)

The OCF represents the proposed optical data transport network connecting compatible motherboard endpoints.

Research areas include:

- Point-to-point optical connections
- Optical waveguide routing
- Wavelength multiplexing
- Optical switching
- Link topology optimization
- Optical power budgeting

The use of an optical switching fabric is a research option, not a requirement for every implementation.

### 5.2 Electro-Optical Interface (EOI)

The EOI connects conventional electronic systems to optical communication pathways.

Its proposed responsibilities include:

- Electrical-to-optical transmission
- Optical-to-electrical reception
- Signal modulation and detection
- Link initialization
- Clocking and synchronization support
- Error monitoring

### 5.3 Photonic Routing Layer (PRL)

The PRL investigates integrating optical pathways into or alongside conventional PCB layers.

Candidate technologies include:

- Polymer optical waveguides
- Glass optical waveguides
- Fiber-based interconnects
- Integrated photonic routing structures

### 5.4 Optical Link Management (OLM)

The OLM is a proposed control subsystem responsible for monitoring and managing optical communication links.

Potential functions include:

- Link health monitoring
- Error detection
- Optical channel allocation
- Link recovery
- Power management
- Diagnostic reporting

### 5.5 Hybrid Electrical Control Layer (HECL)

The HECL retains electrical communication where it remains technically or economically preferable.

Examples include:

- Power delivery
- Ground connections
- Low-speed control signals
- Local chip communication
- System initialization
- Hardware management interfaces

### 5.6 Protocol Adaptation Layer (PAL)

The PAL investigates how existing protocols could operate across optical transport links.

Research targets include:

- PCI Express
- Processor-to-processor interconnects
- Storage communication interfaces
- Memory-system interfaces
- Custom high-bandwidth communication protocols

Protocol compatibility must be verified experimentally. OMA does not currently claim compatibility with commercial CPU, GPU, or DDR memory interfaces.

## 6. Conceptual Communication Flow

```text
+----------------------+
| Source Component     |
| CPU / GPU / I/O      |
+----------+-----------+
           |
           v
+----------------------+
| Electrical Interface |
+----------+-----------+
           |
           v
+----------------------+
| Optical Transmitter  |
+----------+-----------+
           |
           v
+----------------------+
| Optical Waveguide    |
| / Optical Fabric     |
+----------+-----------+
           |
           v
+----------------------+
| Optical Receiver     |
+----------+-----------+
           |
           v
+----------------------+
| Electrical Interface |
+----------+-----------+
           |
           v
+----------------------+
| Destination Component|
+----------------------+
```

This diagram represents a proposed transport path and does not constitute a validated electrical schematic or completed physical design.

## 7. Target Interconnects

| Interface | Research Direction | Main Challenge |
|---|---|---|
| CPU to GPU | Optical high-speed transport | Interface and protocol compatibility |
| CPU to chipset | Optical transport | Latency and integration |
| CPU to memory | Optical bridge research | Strict timing and power constraints |
| PCIe | Optical extension | Link training and protocol compliance |
| Storage | Optical transport bridge | Cost and practical benefit |
| High-speed I/O | Optical transport | Conversion overhead |
| Power delivery | Electrical | Optical power delivery is outside current scope |
| Low-speed control | Primarily electrical | Optical replacement may be inefficient |

## 8. Research Hypotheses

**H1:** Selected high-bandwidth motherboard links can be transported optically while preserving required data integrity.

**H2:** Optical waveguide routing may reduce some high-speed electrical routing and signal integrity constraints.

**H3:** Wavelength multiplexing may improve aggregate communication density under suitable implementation conditions.

**H4:** Optical interconnects may achieve favorable energy efficiency for particular bandwidth and distance combinations.

**H5:** A hybrid architecture may be more practical than a fully optical motherboard.

All hypotheses require modeling or experimental validation.

## 9. Performance Evaluation

OMA will evaluate:

- Raw bandwidth and useful throughput
- End-to-end communication latency
- Energy per useful bit
- Bit error rate
- Optical insertion loss
- Signal integrity
- Thermal sensitivity
- Physical routing density
- Component and manufacturing cost
- System-level reliability

A valid comparison must account for electrical-to-optical and optical-to-electrical conversion, laser power, protocol overhead, and any required error correction.

## 10. Simulation Strategy

Initial simulations will model optical and electrical links under comparable operating conditions.

Candidate scenarios include:

- Different motherboard trace lengths
- Different link bandwidths
- Multiple optical wavelengths
- Different optical conversion latencies
- Alternative communication topologies
- Link power and optical loss budgets

Simulation outputs must distinguish theoretical assumptions from experimentally measured results.

## 11. Development Roadmap

Status reviewed 1 January 2027 at the roadmap evidence audit cutoff. A checked item means the stated research
deliverable exists at the indicated level of evidence. A model, conceptual CAD
or local software test does not establish physical hardware performance.

### Phase 0 - Research Foundation

- [x] Establish the project structure
- [x] Document architecture assumptions ([assumptions](docs/research/assumptions.md))
- [x] Build a reference bibliography ([bibliography](references/bibliography.md))
- [x] Define the initial system model ([model equations](docs/research/models.md))
- [x] Identify intellectual-property and disclosure boundaries ([review boundaries](docs/verification/disclosure-review.md); future disclosures still require review)

### Phase 1 - Architecture Modeling

- [x] Model electrical and optical communication links ([matched-link study](docs/research/matched-link.md))
- [x] Develop optical fabric topology models ([graph abstraction](src/oma/topology.py))
- [x] Define link performance metrics ([model equations](docs/research/models.md))
- [x] Implement parameterized simulations ([software milestone](docs/roadmap.md#completed-software-milestone))
- [x] Add reproducible unit tests ([tests](tests/))

### Phase 2 - Comparative Analysis

- [x] Compare bandwidth and latency in the declared model ([model equations](docs/research/models.md))
- [x] Compare energy efficiency in the declared model ([matched-link study](docs/research/matched-link.md))
- [x] Evaluate conversion overhead in the declared model ([assumptions](docs/research/assumptions.md))
- [x] Investigate modeled scaling limitations ([initial feasibility](docs/feasibility/assessment.md))
- [x] Document feasibility findings ([limitations](docs/research/limitations.md))

The completed 20-case study is hypothetical and reproducible. It does not
validate a 32 Gb/s implementation or establish a measured energy crossover.

### Phase 3 - Experimental Prototype

- [ ] Select suitable optical transceivers (candidate interfaces identified; actual equipment and qualification pending)
- [x] Design a controlled optical link experiment ([operator run card](docs/research/pilot-operator-run-card.md))
- [ ] Measure throughput and errors on physical hardware (local software rehearsal is not a link measurement)
- [ ] Validate simulation assumptions against physical measurements
- [ ] Publish approved experimental findings

### Phase 4 - Optical PCB Research

- [ ] Investigate embedded waveguide fabrication (literature review started; physical process not selected)
- [ ] Evaluate coupling and alignment methods
- [x] Develop conceptual PCB layer structures ([layer model](docs/architecture/pcb-layer-model.md))
- [ ] Investigate thermal and mechanical reliability (nominal fit gauge only; actual assembly and thermal tests pending)
- [ ] Explore hardware manufacturing partnerships

### Phase 5 - System Integration

- [x] Investigate multi-endpoint optical communication at the model level ([graph abstraction](src/oma/topology.py))
- [ ] Evaluate protocol integration (OMA Link P1 and OMA Fabric F1 offline references implemented; real hardware and transport integration pending)
- [x] Develop conceptual system-level architecture models ([architecture](docs/architecture/overview.md))
- [ ] Compare against conventional motherboard designs at system level
- [ ] Assess commercialization feasibility

**Current stage:** Phase 2 simulation analysis complete for the declared study;
Phase 3 pre-experiment work underway, with offline integration replay
complete. Phase 4 and 5 concept work overlaps this sequence. See the [detailed research roadmap](docs/roadmap.md) for upcoming
acceptance gates.

## 12. Current Project Status

**Evidence snapshot (1 January 2027, [audited technical cutoff](https://github.com/KADHIRAVANEG/OMA/commit/aacd59a148a603656a3d66c6b45b91c6f310826d)):**
the assumption-bounded comparison reproduces from source, wheel and source
distribution; the bench method has been rehearsed in software and the
local and hosted offline hardware checks passed. Physical work remains pending. OMA is not a functioning optical motherboard.
The [roadmap evidence audit](history/history.md#1-january-2027-roadmap-evidence-audit)
records 19 of 30 deliverables at their declared evidence level. The
[roadmap handoff](history/history.md#1-january-2027-roadmap-handoff)
records the later cutoff and remaining evidence gates.
The [contribution comparison and experimental discriminator](docs/research/contribution-discriminator.md)
positions the reproducible decision method against prior research without asserting
a novel general crossover or measured hardware advantage.

| Research result | Current evidence | Limitation |
| --- | --- | --- |
| Matched-link comparison | [20-case hypothetical study](docs/research/matched-link.md): 3 copper-lower, 3 optical-lower, 3 unresolved, 6 withheld at positive load, 5 idle | 32 Gb/s per direction is a model input, not measured throughput |
| Parameter sensitivity | [Controls](docs/research/matched-link-controls.md): utilization, power and feasibility assumptions | Lower modeled watts do not establish hardware energy savings |
| Repeated local software control | [Eight independent-offer trials](docs/research/pilot-local-repeatability.md): 799/800 vs 585/800 exact retained payloads out of 800 planned offers per direction without/with a planned collector pause | Anonymous local Unix datagrams; not Ethernet loss, PHY errors or meter data |
| Measurement qualification | [Operator run card](docs/research/pilot-operator-run-card.md), [reconnect gate](docs/research/pilot-reconnect-readiness.md), [meter reference screen](docs/research/pilot-meter-transfer-check.md) | Actual switch, meter and full-window evidence required |
| Target A optical design | [A0 loss and drive gate](docs/research/target-a-a1-path.md); [A1 pin/net review](docs/architecture/target-a-a1-interface-review.md) and [power-state review](docs/architecture/target-a-a1-power-state-review.md) | A0 overload margin -1.4 dB (-2.4 dB after reserve); A1 remains a separate review candidate, not a released circuit |
| Target A diagnostic firmware | [Host controls and AVR build](firmware/README.md) cover byte erasures, stale frames and gated pause/receive epochs | No endpoint flashed, physical throughput, timing or BER measured |
| Target B service boundary | [Stock CM5 Ethernet path and IPv4 loopback replay](docs/interfaces/target-b-cm5-ethernet-stage.md) | External switched Gigabit link is distinct from optical PCIe, DDR or the 32 Gb/s model |
| Mechanical design | [CM5 fit screen](docs/mechanical/CM5-MOUNT-PITCH-SCREEN.md), [STEP/GLB readback](cad/README.md#step-interchange-readback) | Nominal CAD checks do not establish physical fit or a manufacturable optical PCB |
| Experimental protocol references | [OMA Link P1](docs/research/oma-link-p1.md) and [OMA Fabric F1](docs/research/oma-fabric-f1.md) offline matched controls | Not deployed protocols, physical links or Internet standards |
| Integrated replay | [Shared portable replay](docs/verification/hardware-checks.md#shared-portable-replay-december-31) and [history](history/history.md#30-31-december-2026-clean-integration-checkpoint) | Native software, CAD and package reproducibility only; no physical performance claim |
| Verification | [Independent hardware verdicts](docs/verification/hardware-checks.md); [Research foundation](https://github.com/KADHIRAVANEG/OMA/actions/runs/52985725847), [Portable hardware design](https://github.com/KADHIRAVANEG/OMA/actions/runs/52985725795), 1,518 Python tests at this evidence snapshot | Recorded ERC/DRC pass; optical reference window FAIL; requirement closure BLOCKED; physical validation NOT AVAILABLE; fabrication NOT RELEASED |

### Reproduce the matched-link study

From the repository root, using Python 3.12 or newer:

```sh
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link \
  benchmarks/matched-link-hypothetical.json --output results/matched-link.json
sha256sum results/matched-link.json
```

Frozen output SHA-256:
`9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c`.

The [model documentation](docs/research/matched-link.md) defines the inputs
and interpretation. In this input set, about 25.96 cm is the conservative joint
loss-budget limit, not a measured maximum reach or energy crossover by distance. A digest match demonstrates reproducibility, not
accuracy of a real link. For the first physical session, establish
same-medium repeatability and independently matched delivered traffic
before using both switch AC inputs to compare copper and fiber. The
Gigabit pilot cannot validate 32 Gb/s motherboard performance.

## 13. Repository Organization

See the [research history](history/history.md) for chronological project, manuscript and publication progress.

```text
OMA/
|-- README.md
|-- LICENSE
|-- docs/             Architecture, research, requirements, verification
|-- history/          Chronological research and publication record
|-- src/oma/          Analytical models and measurement evidence tools
|-- scenarios/        Hypothetical scenario inputs
|-- benchmarks/       Reproducible matched-link study inputs
|-- tests/            Software and artifact checks
|-- hardware/         Prototype and motherboard design candidates
|-- cad/              Parametric and nominal mechanical artifacts
|-- firmware/         Target A diagnostic endpoint implementation
|-- fpga/             Portable test logic
|-- manufacturing/   Proposed procedures and gates
|-- photonics/       Optical design calculations
|-- references/      Bibliography and source register
|-- tools/           Research and engineering utilities
`-- visualization/   Interactive architecture workbench
```

## 14. Research Integrity

OMA follows these principles:

- Distinguish established technology from original proposals.
- Cite prior work accurately.
- Do not fabricate experimental results.
- Document all simulation assumptions.
- Make performance calculations reproducible where publicly disclosed.
- Avoid unsupported claims of novelty or superiority.
- Separate conceptual designs from validated hardware.
- Review intellectual-property implications before publishing sensitive designs.

## 15. Intellectual Property and Usage Restrictions

**Copyright © 2026 Kadhiravan EG. All Rights Reserved.**

This repository is publicly accessible for viewing and research awareness.

No open-source license is granted.

Except for rights required by GitHub's Terms of Service or applicable law, no permission is granted to reproduce, modify, redistribute, sublicense, or commercially exploit the original protected contents of this repository without prior written authorization from the copyright holder.

Public availability does not imply permission for unrestricted reuse.

Copyright protection does not extend to unprotectable ideas, facts, or independently developed implementations.

No patent license is granted by this notice. Patent rights, if any, are separate from copyright.

For permission requests, contact the repository owner through GitHub.

## 16. Contributions

OMA is currently a maintainer-controlled research initiative.

Issues may be used for technical discussions, research references, and suggestions.

Pull requests and code contributions require prior maintainer approval. Submitting a contribution does not guarantee its acceptance or publication.

Contributors must not submit third-party confidential material, proprietary designs, or content they do not have permission to share.

## 17. Disclaimer

OMA is an experimental research project.

The architecture, models, and proposed implementations are provided for research discussion and feasibility evaluation.

No guarantees are made regarding performance, reliability, manufacturability, commercial suitability, or compatibility with existing hardware.

## 18. Project Identity

**Project:** OMA  
**Full Name:** Optical Motherboard Architecture  
**Category:** Hardware Architecture Research  
**Research Focus:** Optical Interconnects and Photonic Motherboard Communication  
**Project Initiator:** Kadhiravan EG  
**Initial Research Year:** 2026  
**Status:** Model-based feasibility study and experimental preparation

---

**OMA - Exploring the future of optical-first motherboard communication.**

## Working research foundation and interactive workbench

The implementation provides the analytical software foundation and local
architecture workbench; it does not validate physical hardware.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/oma validate scenarios
.venv/bin/oma run scenarios/short-optical.yaml --output results/short-optical-run --plots
.venv/bin/oma benchmark scenarios --output results/benchmark-run
.venv/bin/pytest -q
```

Requires Python 3.12+. The installable `oma-sim` package is under `src/oma`;
configurations are under `scenarios`, tests under `tests`, and local generated
results under ignored `results/`. Each legacy CLI run or benchmark requires a
new or empty output directory; choose a different path for repeat runs.
CSV/JSON reports and six figure types are
reproducible from the example scenarios. Every example numeric input is explicitly
hypothetical. The CLI prints raw/useful bandwidth and modeled power. JSON includes
all assumptions, propagation/packet latency, loss, availability and energy metrics.
See [model equations](docs/research/models.md), [assumptions](docs/research/assumptions.md),
[limitations](docs/research/limitations.md), and [next milestones](docs/roadmap.md).
The roadmap checkboxes above identify completed deliverables at their stated
evidence levels, not a hardware completion claim; software capabilities are listed in
[system requirements](docs/specifications/system-requirements.md).

The interactive model is local in [`visualization/`](visualization/README.md):

```bash
cd visualization
npm ci
npm run dev
```

It provides original 3D motherboard geometry, optical routes, route-following
logical pulses, inspection, layer toggles/exploded view, electrical comparison,
validated simulator JSON import and PNG/GLB/configuration exports. No performance
values are displayed until matching simulation data is loaded. See the
[3D architecture specification](docs/architecture/3d-architecture.md).

All Rights Reserved notices remain in force. CI checks software only and does
not publish releases, models, documentation or deployment artifacts.

### Initial software milestone status

The simulation foundation and interactive architecture workbench are implemented.
The viewer organizes tools into Overview, Components, Layers, Data flow, Simulation
and Settings; **Fit board** restores the full model after zooming or panning.
See [testing evidence](docs/testing-report.md) and the
[next research milestones](docs/roadmap.md). This is completion of the initial
software milestone, not experimental validation of an optical motherboard.

## Hardware engineering phase: M0 and M1

OMA is a hardware research project. The initial software milestone above does not
mean that the motherboard or a physical optical link has been completed.

A local engineering iteration now includes requirements and a gap analysis, an
editable KiCad Target A adapter, routed PCB, BOM, optical power-window calculation,
AVR link-test firmware, portable PRBS logic and parametric engineering CAD. Start
with [hardware status](docs/verification/milestone-status.md),
[the prototype design](hardware/prototype/README.md),
[requirements](docs/requirements/hardware-requirements.md) and
[the release gate](docs/manufacturing/prototype-release-gate.md).
The candidate is **not released for fabrication**: optical power closure, supplier
footprint/rail review, disclosure review and physical measurements remain open.
All Rights Reserved. No hardware functionality is claimed without measured evidence.
