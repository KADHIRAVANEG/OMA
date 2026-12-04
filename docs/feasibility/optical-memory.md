# Optical memory feasibility gate — Proposed

DDR is a synchronous controller/PHY interface, not an abstract byte stream.
Command/data/strobe timing, training, refresh, rank organization and controller
latency budgets must be taken from an authorized selected memory/PHY specification.
No numerical DDR timing is invented and no direct optical DIMM connection is designed.

A defensible research option is packet transport from an accessible processor or
FPGA boundary to a remote electronic memory controller and its local electrical
memory. It requires clock-domain crossing, queues, backpressure, ordering, atomics,
error reporting and bounded latency. Converter delay plus serialization and
round-trip response time must fit a stated system contract. Tuning/laser/controller
power may dominate and must be measured. Alternatives include software-managed
remote memory and a custom packet memory device, each requiring explicit semantics.

Before implementation: choose the host interface, obtain specifications/rights,
measure link behavior, simulate the complete timing path and review fail-stop
semantics. Target A UART throughput/latency does not substantiate DDR feasibility.
