# CM5 PCIe expansion boundary for a future optical bridge

Status: feasibility review, not a selected controller, schematic or
fabrication release. The first Target B service remains the
[external switched Gigabit Ethernet path](target-b-cm5-ethernet-stage.md).
The CM5 expansion interface is an independent research candidate,
not the host interface exercised by the loopback experiment.

## The host-side cut is narrower than the optical hypothesis

The CM5 product documentation identifies a single Gen 2 PCIe lane
at the root complex; the CM5IO M.2 connector is the reference exposure
of that expansion interface. The module datasheet section 2.3 treats
Gen 3 operation as unsupported. Neither an adapter nor an optical
engine can add lanes to this root link.

Using the Gen 2 signaling rate and line encoding given by PCI-SIG:

| Quantity | One direction | Sum of both directions |
| --- | ---: | ---: |
| Raw serial signaling, one Gen 2 lane | 5 GT/s | 10 GT/s |
| Encoding-only data ceiling (8 decoded bits per 10 serial bits) | 4 Gb/s | 8 Gb/s |
| Equivalent decoded byte rate, before protocol overhead | 500 MB/s | 1000 MB/s |

Rates use decimal SI units. The line-code ceiling is not application
goodput: headers, flow control, link management, retries, endpoint
transactions and driver overhead still consume capacity. An
application's bytes may cross the host link more than once.

For a reference cut where every forward delivered useful bit must
cross the sole host TX lane at least once without compression, its
long-run application goodput cannot exceed the decoded 4 Gb/s ceiling;
reverse delivery has the analogous RX constraint. Even an invented
32 Gb/s optical engine on that cut cannot elevate either direction
above the weaker host interface. This is an upper bound, not a measured
4 Gb/s result. Counting the opposite direction cannot qualify a
single-direction workload. A hypothetical 64 Gb/s duplex optical line
capacity and an 8 Gb/s duplex decoded host ceiling have different
reference planes, so their ratio is not a measured efficiency.

A programmable local source or sink downstream of this host cut could
drive a faster independent optical experiment. It would supply evidence
about the downstream engine/link, not CM5-to-remote-host throughput.
Replay, buffering or data reduction may also alter the number of bits
crossing the cut; they must be disclosed rather than counted as
transparent host payload. A short burst draining a prefilled buffer
does not remove the sustained constraint.

## Separate data, clock, control and energy requirements

A limited offline comparison of the current CM5 module datasheet and
the official CM5IO revision 2 design archive (SHA-256
`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`)
confirms that the reference M.2 schematic sheet treats the TX/RX
pairs, reference clock, clock request, reset, wake and power-enable
signals separately. It includes a local M.2 supply domain. This
identifies reference design responsibilities; no circuit or vendor
pinout is redistributed. The datasheet pin table has an inconsistent
polarity description for the TX_N name; the explicit differential
pair naming and reference schematic should be reconciled with the
vendor before assigning physical pins in any new layout.

| Responsibility | Evidence needed before implementation |
| --- | --- |
| Data path | One supported host root port, an identified compatible endpoint and driver, exact TX/RX direction and electrical reference planes, separate channel/link-training review |
| Coupling and reference clock | Account for module TX coupling already present and endpoint TX coupling toward module RX; demonstrate the endpoint's clock architecture is compatible with the host and its clock-request behavior |
| Control and reset | Verify host reset and power-enable semantics for the selected endpoint; do not depend on wake control that the module datasheet identifies as unsupported in software |
| Service semantics | Terminate host transactions in a documented endpoint, then define independent payload framing, queue bounds, ordering, errors and restart policy on the optical side |
| Local power and thermal | Qualify actual endpoint load, reference/carrier supply and startup; distinguish bridge/endpoints/optics/clock power from host or switch-only metrics |

The minimum evidence for a native electrical baseline is a selected
supported endpoint and driver, recorded negotiated generation and
width, independently verified directional application delivery, and
retained failure/recovery observations. Successful PCIe enumeration
alone does not prove useful payload delivery or signal margin. A
raw optical module does not terminate PCIe transactions, and two
root-complex host ports do not automatically constitute a peer link.
Transparent optical PCIe would require a separately qualified
architecture; the proposed OMA interface translates application
service at a defined endpoint.

No endpoint is selected, no physical signals or rates were measured,
and the original matched-link 32 Gb/s simulation is not reinterpreted
as a Gen 2 or CM5 measurement. No change to the experimental Gigabit
carrier path or the printable fit gauge.

The independent [M.2 retention and mechanical service review](../mechanical/CM5-M2-RETENTION.md)
identifies the four reference retention datums. An exact endpoint card,
retainer, installed clearance and optical connector service path are still
required; the nominal host-card form factor does not establish those gates.

The [local M.2 power allocation review](CM5-M2-POWER-BOUNDARY.md)
separately identifies the shared reference rail and the upstream
power constraint. Do not use the regulator's component current rating
as the optical endpoint allocation or as a measured rail capability.

The [commercial SFP endpoint screen](CM5-SFP-ENDPOINT-CANDIDATE.md)
identifies a one-port Gigabit candidate and a manufacturer/upstream
driver discrepancy that must be resolved before selection.

## Primary references

- Raspberry Pi [CM5 datasheet RP-008180-DS-9](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-9-cm5-datasheet.pdf),
  build dated 17 December 2026, sections 1.3, 2.3.1, 2.3.2 and the
  specifications pin table.
- Raspberry Pi [CM5IO datasheet RP-008182-DS-3](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf),
  Release 3 section 4.1, and [official CM5IO design files](https://pip.raspberrypi.com/categories/1098-design-files),
  revision 2 archive, PCIe-M2 sheet.
- PCI-SIG [PCI Express signaling and encoding FAQ](https://pcisig.com/how-does-pcie-30-8gts-double-pcie-20-5gts-bit-rate),
  Gen 2 bandwidth per lane per direction.
