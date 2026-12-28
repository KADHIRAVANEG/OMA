# Next research milestones

1. **Calibration and evidence:** verify primary references, choose a conventional
   channel and an accessible optical transceiver pair, record measurement conditions
   and uncertainty. Preserve hypothetical examples as separate experiments.
2. **Controlled link experiment:** maintainer-reviewed apparatus; measure loss,
   BER, converter delay and total input power at matched traffic and temperature.
   Record test scripts, equipment calibration and raw data before performance claims.
3. **Model refinement:** validate against measurements; add burst faults, bounded
   retries, FEC, thermal tuning, heterogeneous graph resources and queue scheduling.
4. **Physical routing study:** approved nonconfidential stack candidates, actual
   bend/crossing/coupling limits, mechanical envelopes and tolerance analysis.
5. **Endpoint integration:** establish a timing/ordering contract and a legal route
   to controller access before investigating a protocol-specific PAL prototype.

The interactive 3D model supports architecture review; it is not an intermediate
manufacturing file. Novel implementation details require private maintainer review
before any public disclosure or release. No deployment or publication is automated.

## Completed software milestone

The initial research foundation and interactive architecture workbench are
implemented. The package includes validated electrical/optical analytical models,
energy and reliability accounting, five graph topology forms, six scenarios,
comparison exports and plots. The local 3D viewer includes six focused sections,
component inspection, layered geometry, route animations, simulation imports,
camera framing and local PNG/GLB/configuration exports. Automated checks cover
these behaviors; see [verification evidence](testing-report.md).

This completes the initial software milestone only. Calibration, measured hardware
validation and detailed physical integration remain the research milestones above.

## Research sprint: 23 December 2026 to 1 January 2027

This is a work plan, not a record of completed experiments. The matched-link
study is an assumption-bounded simulation and the separate Gigabit bench
remains unmeasured. Work in independently tested research branches, retain
the original replay, and mark milestones blocked if required inputs are
unavailable. Do not substitute a demonstration for a qualified measurement.

| Date (IST) | Milestone | Acceptance evidence |
| --- | --- | --- |
| Dec 23 | Research baseline and readiness | Frozen replay, clear first-session gates, runnable evidence checks |
| Dec 24 | Software experiment rehearsal | Separate sender and receiver records; positive and refusal controls; local-only or synthetic label |
| Dec 25 | Measurement rigor | Repeatability and uncertainty gates, equivalent delivered service, preserved excluded runs |
| Dec 26 | Channel and architecture feasibility | Primary-source loss, power and interface boundaries; no unsupported calibration |
| Dec 27 | Manuscript evidence checkpoint | Traceable claims, original figures, reproducibility and limitations; author and venue review separate |
| Dec 28 | Physical integration | Nominal printable fit gauge, mesh/dimensional QA, mounting and clearance limitations |
| Dec 29 | Experimental OMA Link protocol | Defined local use case, frame/sequence/error handling, conformance vectors and bounded parser tests |
| Dec 30 | Experimental OMA Fabric overlay | Defined endpoint services over existing IP, isolated prototype and matched-service baseline |
| Dec 31 | Independent integration | Clean checkout, replay, regression tests, exact evidence versions |
| Jan 1 | Final sprint audit | Verified deliverables and explicit unresolved dependencies |

Read the [first bench operator card](research/pilot-operator-run-card.md)
before setting up a physical comparison. If the equipment is unavailable,
complete the software controls without inventing physical measurements.

### Protocol tracks

The proposed [logical interfaces](architecture/interfaces.md) already
include an endpoint-to-PAL boundary and framed bits at the optical interface.
The low-rate [Target A implementation](../firmware/README.md) is a diagnostic
baseline, not a commercial interconnect or the modeled 32 Gb/s link.

* **OMA Link** is the experimental local data-link protocol between
  controlled endpoints. The selected [P1 offline reference](research/oma-link-p1.md)
  specifies framing, versioning, bounded recovery and exact-payload evidence.
  Throughput, reliability and physical interoperability remain unmeasured.
* **OMA Fabric** names a separate proposed communication overlay layer for
  logical endpoint communication over existing Internet Protocol. It is
  distinct from the physical Optical Communication Fabric (OCF) subsystem.
  The [F1 offline reference](research/oma-fabric-f1.md) checks bounded
  application records, static dispatch and independent exact responses.
  Future network work must retain standard transport and security semantics. It is not a
  replacement for IP, a registered protocol number, or a deployed standard.

Compare equivalent delivered service, including framing and recovery costs.
Use established IP and transport specifications such as
[RFC 8200](https://www.rfc-editor.org/rfc/rfc8200),
[RFC 8085](https://www.rfc-editor.org/rfc/rfc8085), and
[RFC 9000](https://www.rfc-editor.org/rfc/rfc9000).
Do not claim novelty, speed, or energy advantages without a prior-art
review and independently reproducible evidence. Keep detailed novel
implementation disclosures subject to maintainer review.
