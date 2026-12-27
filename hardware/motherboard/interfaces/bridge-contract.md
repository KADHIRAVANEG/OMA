# Target B bridge requirements - Proposed

Commercial CPU/GPU/DDR devices are not assumed to expose optical I/O. A bridge
needs an accessible electrical endpoint/controller, a defined payload contract,
clock-domain crossings, timing/ordering guarantees, flow control, error containment,
training/reset and complete power/thermal budgets. No undocumented socket pinout is
specified. These are implementation dependencies, not empty verified interfaces.

| Payload role | Candidate boundary | Required evidence before circuit implementation |
|---|---|---|
| CPU–accelerator | FPGA/custom controller or supported expansion endpoint | Licensed protocol access, lanes, reference clock, training and latency |
| CPU–CPU | Supported coherent or noncoherent endpoint | Vendor ordering/coherency/timeout contract; no transparent optical claim |
| Memory | Controller-side packetized bridge to local memory controller | Bounded round-trip, buffering, refresh, atomicity and failure semantics |
| Storage | Packet transport between documented controllers | Command semantics, completions, recovery and throughput |
| Peripherals | Defined controller payload boundary | Electrical/traffic classification and power tradeoff |

Target A validates only the engineering method for asynchronous framed transport.
It cannot validate any commercial processor or memory interface by analogy.

## First supported service boundary

The [staged CM5 Ethernet design](../../../docs/interfaces/target-b-cm5-ethernet-stage.md)
selects a Linux UDP application boundary using the stock CM5 and CM5IO Ethernet
path. Optical conversion occurs only in external switch SFPs. A bounded loopback
control verifies OMA1 datagram handling and file replay; no board or switch has
been tested. This route leaves all processor, memory, PCIe and coherency interface
requirements above open; it neither replaces those transports nor closes them.

The [CM5 PCIe expansion boundary review](../../../docs/interfaces/CM5-PCIE-BRIDGE-BOUNDARY.md)
quantifies the supported host-link ceiling and separates endpoint data,
clock, reset, software and local-power prerequisites from the optical path.
