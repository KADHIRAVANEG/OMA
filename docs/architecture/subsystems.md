# Proposed subsystem responsibilities

All entries are conceptual. Possible implementations are options, not original detailed designs or selected hardware.

## OCF — Optical Communication Fabric

**Purpose:** Logical payload connectivity and shared-resource allocation.

**Responsibilities:** Transport payloads, expose capacity, account for arbitration and contention.

**Inputs and outputs:** Framed payload and route request → received frames and status.

**Dependencies:** EOI, PRL, OLM, PAL.

**Assumptions:** Endpoints can be bridged; resource allocation is finite.

**Limitations:** No coherent memory or protocol compliance is established.

**Possible implementations:** Dedicated fibers; passive shared medium with scheduled access; switched paths.

**Verification strategy:** Graph reachability, capacity and failure tests; later traffic-generator measurements.


## EOI — Electro-Optical Interface

**Purpose:** Boundary between electronic endpoints and optical transport.

**Responsibilities:** Modulate, detect, recover data; expose conversion power and delay.

**Inputs and outputs:** Electrical symbols and laser supply → optical channels; received light → electrical symbols.

**Dependencies:** PAL, PRL, power and thermal management.

**Assumptions:** Conversion latency and active/idle power must be specified independently.

**Limitations:** No receiver sensitivity or BER-versus-power model is calibrated.

**Possible implementations:** Discrete transceivers; packaged photonic engines with external or integrated source.

**Verification strategy:** Link delay and energy equations; later calibrated optical power and BER measurements.


## PRL — Photonic Routing Layer

**Purpose:** Physical pathway responsibility, distinct from logical graph routing.

**Responsibilities:** Account for length, bends, coupling, crossings, layer transitions and optical budgets.

**Inputs and outputs:** Optical launch and selected physical route → delivered optical power.

**Dependencies:** EOI, mechanical stack, manufacturing process.

**Assumptions:** Propagation uses group index; losses add in dB.

**Limitations:** Simulator uses lumped losses; no mode solver, fabrication layout or automatic clearance sign-off.

**Possible implementations:** Fiber harness; polymer/glass waveguides; package photonic routing.

**Verification strategy:** Loss arithmetic tests; later cutback, bend/coupling and environmental tests.


## OLM — Optical Link Management

**Purpose:** Logical monitoring and recovery responsibility.

**Responsibilities:** Link availability, diagnostics, allocation, failure isolation, power policy.

**Inputs and outputs:** Health/error telemetry and policy → state and channel assignments.

**Dependencies:** EOI diagnostics, HECL initialization, OCF.

**Assumptions:** Independent availability and BER are external inputs.

**Limitations:** No management firmware or dynamic recovery state machine implemented.

**Possible implementations:** Embedded controller; host policy service; instrumented research controller.

**Verification strategy:** Deterministic outage/retransmission tests; later fault injection and recovery measurements.


## HECL — Hybrid Electrical Control Layer

**Purpose:** Retained electrical power, ground, boot and selected control.

**Responsibilities:** Initialize endpoints, manage rails, provide dependable control paths.

**Inputs and outputs:** Supply and low-speed requests → rails, reset and management messages.

**Dependencies:** Conventional electrical design, OLM and EOI.

**Assumptions:** Optical endpoints require electrical support.

**Limitations:** No board power integrity, safety circuit or sequencing implementation.

**Possible implementations:** Conventional regulator banks and management buses; retain local copper links.

**Verification strategy:** Review power dependencies; later rail sequencing and control-path failure experiments.


## PAL — Protocol Adaptation Layer

**Purpose:** Logical adaptation boundary for electronic payload protocols.

**Responsibilities:** Frame payloads, account for overhead and timing; define ordering/retry semantics.

**Inputs and outputs:** Endpoint requests → transport frames → reconstructed responses.

**Dependencies:** EOI, OCF, endpoint controller access.

**Assumptions:** Access to endpoint interfaces and timing budgets must be established.

**Limitations:** PCIe, DDR and processor compatibility are unverified; no bridge implementation.

**Possible implementations:** Research endpoint FPGA bridge; custom transport controller; explicit protocol-specific adapter.

**Verification strategy:** Payload-efficiency and retry arithmetic; later protocol-specific conformance and ordering tests.
