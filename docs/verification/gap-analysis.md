# Hardware directive gap analysis

Baseline: repository at e9bab2d. Existing analytical Python models, six hypothetical
scenarios, tested local visualization and research prose are preserved. These are
supporting software only. No physical optical link, PCB or motherboard was validated.

| Milestone | Baseline gap | Work in this hardware iteration | Remaining evidence gate |
|---|---|---|---|
| M0 | No measurable hardware requirements or risk/traceability register | Requirements, two-target architecture, interfaces, risks and disclosure boundary | Independent architecture review and calibrated cost/availability evidence |
| M1 | No actual circuit, PCB, firmware or link budget | Original editable adapter circuit/PCB, BOM, framed link tester, PRBS RTL, budget calculations | Optical operating-window closure, procurement, footprint/electrical review |
| M2 | Presentation meshes only | Parametric engineering adapter assembly, drawings and neutral exports where tool-supported | Supplier part/drawing verification and assembly review; no fabrication release |
| M3 | No physical hardware | Build, bring-up, safety, test and evidence collection procedures | Authorized procurement, fabrication, assembly and lab measurements |
| M4 | Logical subsystems only | Target B hardware/interface responsibility contracts and proposed stack | Accessible controller interfaces, timing contracts and custom silicon decisions |
| M5 | No characterized embedded optical process | Process-selection and coupon test requirements | Foundry/fabricator capability data, measured bend/crossing/coupling behavior |
| M6 | No hardware review package | Evidence/status matrix and release gate | All unresolved review and physical evidence gates |

This iteration is a design candidate, not a completed hardware project. Status
labels are restricted to Proposed, Designed, Analytically checked, Simulated,
Design-rule checked, Ready for review, Fabricated, Assembled, Tested, Validated.
No Fabricated/Assembled/Tested/Validated hardware status is assigned.
