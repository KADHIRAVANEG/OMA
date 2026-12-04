# Target B hardware responsibility contract — Proposed

A future board comprises electronic compute endpoints, local memory controllers,
accelerator controllers, storage/peripheral controllers, EOI engines, optical paths,
management controllers, electrical regulators, ground planes and cooling structures.
The six OMA subsystem responsibilities remain defined in the existing architecture
specification, with the following hardware realization gates.

| Function | Target A evidence | Target B requirement before implementation |
|---|---|---|
| OCF transport | Two direct POF directions and framed UART source/checker design | Traffic matrix, full-duplex capacities, contention and failure domains |
| EOI conversion | LED current driver and integrated detector receiver | Selected high-rate engines with bounded electrical/optical/thermal specifications |
| PRL routing | Keyed external fiber and package board footprints | Qualified physical waveguides/couplers, crossing/bend rules and loss margin |
| OLM management | Timeout, framing/CRC, bit/erasure/sequence diagnostics | State machine for discovery, training, allocation, degraded mode and recovery |
| HECL support | Local regulated supply, common reference, external endpoint boot | Rail sequencing, isolation, management reliability and power integrity |
| PAL semantics | Explicit custom byte framing, no commercial protocol | Defined endpoint access, ordering, retries, credits, timeouts and protocol rights |

Clocking: local electronic clocks remain at each endpoint. High-rate links need
qualified CDR/reference-clock architecture, CDC protection and skew/latency bounds.
Reset must force optical outputs into a safe idle state before payload enable.
Faults must not return silently corrupted payloads or make memory acknowledgments
ambiguous. Thermal design must include source, receiver, controller, regulator and
stabilization power, not only waveguide dissipation.

For memory use a separately qualified packet/controller boundary; retain local
copper DRAM timing. Storage and peripheral research must likewise choose documented
controllers rather than assuming an optical physical path translates a protocol.

Quantify physical routing reduction with an eligible-net inventory, electrical
escape requirements, waveguide area, coupled-port density and keepouts. The first
adapter cannot substantiate the >50% target. Manufacturing cost and repair/yield
require supplier/process quotations and experiments. No custom processor package
or embedded optical PCB is ready for implementation from this contract alone.
