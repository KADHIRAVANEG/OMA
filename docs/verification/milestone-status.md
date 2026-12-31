# M0/M1 engineering status

M0: requirements, two-target architecture, interfaces, initial feasibility, risk,
prior-art boundaries and hardware plan are Ready for review. A comprehensive prior-
art/FTO review, supplier cost quotes and system interface evidence remain open.

M1: editable circuit, routed electrical PCB, BOM, optical-window calculation,
AVR endpoint code and portable PRBS RTL are Designed. Circuit/layout checks and
software/HDL simulations are evidence only for their respective categories.
The A-05 analytical optical window remains failed; requirement closure is
blocked. Recorded design-rule checks pass, but tool execution, physical
validation (not available), and fabrication release (not released) are
independent statuses. See [hardware checks](hardware-checks.md) for verdicts.
No complete functioning prototype is claimed. A1 now has a [review-only pin/net
and power-state candidate](../architecture/target-a-a1-interface-review.md) with
open electrical and optical gates; no A1 schematic/layout is released. Target A
host controls and the AVR build are recorded independently of hardware release.

M2: adapter mechanical source, STEP/STL/GLB/drawing and envelope-interference check
exist. Fitted component tolerances, solder process and supplier/fabricator review
remain open. No fabrication package is released.

M3 requires authorized physical procurement/fabrication/assembly and the laboratory
procedure. M4/M5 depend on supported processor/controller interfaces and qualified
optical PCB processes. The [CM5 staged Ethernet service](../interfaces/target-b-cm5-ethernet-stage.md)
has a bounded local IPv4 replay, not physical Ethernet or processor interface
validation. M6 remains a future engineering review, not this report.
See [requirements traceability](requirements-traceability.csv) and the release
gate. The matrix records partial evidence, including failed calculations.
In particular, A-05 is analytically checked and explicitly failed; the
A-02 ideal throughput and A-09 assumed power are not measured acceptance
evidence. The reference audit's `unresolved_evidence` list means rows with
no evidence file cited. Other rows also have open acceptance gates.
No hardware has status Fabricated, Assembled, Tested or Validated in this
iteration.
