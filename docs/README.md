# OMA project documentation

Optical Motherboard Architecture is a hybrid interconnect research initiative.
The model, the diagnostic prototype and the nominal printable gauge are
distinct artifacts. Start with the path relevant to the work you need.

| Task | Entry point |
| --- | --- |
| Understand the system | [Architecture overview](architecture/overview.md), [subsystems](architecture/subsystems.md), [interfaces](architecture/interfaces.md) |
| Reproduce and interpret the copper/optical comparison | [Research quick start](research/README.md), [matched-link method](research/matched-link.md), [benchmark input](../benchmarks/matched-link-hypothetical.json) |
| Review source-backed assumptions | [Prior art](research/prior-art.md), [assumptions](research/assumptions.md), [limitations](research/limitations.md) |
| Inspect the CM5 carrier and print geometry | [Mechanical print guide](mechanical/README.md), [interface integration](interfaces/raspberry-pi-oma-integration.md), [PCIe host boundary](interfaces/CM5-PCIE-BRIDGE-BOUNDARY.md), [external root-host evidence](interfaces/CM5-ROOT-HOST-EVIDENCE.md) |
| Review the low-rate optical diagnostic baseline | [Target A design](../hardware/prototype/README.md), [firmware](../firmware/README.md), [UART format](interfaces/prototype-uart.md) |
| Plan a distinct Gigabit pilot | [Bench operator card](research/pilot-operator-run-card.md), [Target B integration](interfaces/target-b-cm5-ethernet-stage.md) |
| **OMA Link (P1)** - experimental local data-link protocol | [Selected profile and replay](research/oma-link-p1.md), [known framing references](research/link-framing-reference.md) |
| **OMA Fabric (F1)** - proposed communication overlay layer | [Selected F1 profile and replay](research/oma-fabric-f1.md), [roadmap and standards](roadmap.md#protocol-tracks) |
| Check what was actually verified | [Hardware checks](verification/hardware-checks.md), [test evidence](testing-report.md), [release gates](manufacturing/prototype-release-gate.md) |
| Understand requirements and progress | [Hardware requirements](requirements/hardware-requirements.md), [risk register](requirements/risk-register.md), [roadmap](roadmap.md), [project history](../history/history.md) |

The 32 Gb/s-per-direction matched-link study is hypothetical. The Gigabit
pilot has no qualified physical measurements. Target A A0 is not released
for fabrication; A1 remains at review. The CM5 gauge is a nominal flat
fit artifact, not a functional board or physical fit certificate.
