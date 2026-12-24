# M0 hardware requirements

Target A uses two identical original optical adapter boards and two documented
5-V UART endpoints. Fiber crosses between A TX/B RX and B TX/A RX. Start at
250 kbaud 8N1; this is a design target, not measured performance or a 5-Mbaud claim.
Target B remains a system research architecture, with explicit bridge dependencies.

| ID | Requirement / design target | Acceptance evidence |
|---|---|---|
| A-01 | Two independent optical directions, 1 m POF each | Captured sequence and diagnostic logs for both endpoints |
| A-02 | UART 250000 bit/s, 8N1; useful payload ≥100000 bit/s per direction | Payload counter / monotonic measurement interval; no errors/erasures |
| A-03 | Electrical rails at every receiver/driver 4.75–5.25 V | Calibrated DMM plus oscilloscope at idle and continuous activity |
| A-04 | Maximum LED DC current <80 mA; resistor dissipation derated | Worst-case calculation plus current measurement |
| A-05 | Received optical power strictly within −21.6…−9.5 dBm with ≥1 dB reserve each side | Calibrated on-state extrema and separate off-state evidence with uncertainty; [optical detector chain](../verification/target-a-optical-metrology.md), not average power alone |
| A-06 | Zero observed payload bit errors, zero frame/overrun/sequence-loss events in at least 3 million evaluated payload bits **per direction** | Separate conditional 95% payload mismatch upper limit about 1e-6; zero erasures and reconciled complete epochs in both directions |
| A-07 | Stretch conditional 95% payload mismatch upper limit at most 1e-9 **per direction** | At least 2.996e9 evaluated payload bits per direction, zero errors/erasures, complete reconciled epochs; not PHY BER |
| A-08 | Physical electrical-input-to-output latency ≤10 us at agreed probe thresholds | Two-channel scope; separate serialization and software timing |
| A-09 | Adapter 5-V rail current ≤200 mA and total input power ≤2 W at 9–12 V | Measurement including regulator and indicator; exclude/report endpoints separately |
| A-10 | Case temperatures <60°C at 20–30°C ambient and 1 hour worst-case activity | Contact measurement/thermal image with emissivity notes |
| A-11 | 80×50×1.6-mm two-layer electrical PCB; M3 clearance holes | Drawing/PCB comparison and caliper inspection; thickness ±0.15 mm target subject to fabricator agreement |
| A-12 | No direct line of sight into optical ports; no mains wiring on prototype | Inspection and supervised bring-up checklist |
| A-13 | Detect missing frames, UART framing/overrun and link inactivity | Fault-injection tests and actual unplug/replug experiments |
| A-14 | BOM cost ≤US$250 for two adapters excluding endpoints/equipment (planning target) | Dated distributor quotes plus PCB/assembly/shipping; not yet quoted |
| A-15 | Optical interface uses manufacturer connector; no assumed micrometer alignment tolerance | Keyed insertion and manufacturer mating geometry; bench insertion-loss repeatability over 10 cycles |
| B-01 | Replace >50% of an explicitly inventoried set of eligible high-speed board payload routes | Future netlist/traffic inventory comparison; exclude power/control and count endpoint escape routes |
| B-02 | Quantify bandwidth, latency, energy, cost and routing density under matched traffic | Calibrated common-condition measurements/models, not visualization |
| B-03 | Processor, accelerator and memory need supported electronic bridge/controller interfaces | Vendor documentation and timing/ordering contract before circuit design |

No OMA product-level lifetime/availability or thermal compliance is asserted.
Bench reliability screening: 100 controlled link reset cycles, 10 cable mate cycles,
1-hour error-free run initially; these do not establish field MTBF.
The one-hour screen is distinct from A-07. See the [directional exposure
control](../verification/target-a-directional-exposure.md) for the sample
rounding, time floor and fail-closed summary replay.
