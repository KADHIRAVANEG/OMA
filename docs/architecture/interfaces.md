# Logical interfaces

No pinouts, PCB artwork, standard connector definitions or commercial compliance
claims are supplied. All interfaces below are proposed responsibility contracts.

| Boundary | Request/input | Response/output | Open questions |
|---|---|---|---|
| Endpoint ↔ PAL | Payload, ordering and destination | Payload, completion/error | Endpoint access, protocol timing and coherency |
| PAL ↔ EOI | Framed bits, enable | Recovered bits, counters | Clocking, framing, FEC and flow control |
| EOI ↔ PRL | Optical launch, coupling | Received optical power | Sensitivity, wavelength, polarization, loss |
| OLM ↔ EOI/OCF | State query, allocation | Health and channel status | Failure detection and recovery time |
| HECL ↔ all | Power, boot, reset, management | Ready/fault | Rail sequencing, control availability |

Simulation interchange schema 1: a scenario name, provenance, link records and
logical topology report. Each link has `id`, `source`, `destination`, `link_type`,
`distance_m`, `validation_status: simulated_unvalidated`, parameters, and all
metrics named in [models](../research/models.md). Unavailable latency or energy
is JSON `null`; NaN and infinity are prohibited in exported files.
The visualization validates these records locally. No performance is inferred
from mesh dimensions. Link IDs must match the scene and technology mode.

For future local-link framing research, use the
[known-method byte-length reference](../research/link-framing-reference.md)
before selecting any experimental format. This is an offline accounting
control, not a change to the existing interfaces.

[OMA Link P1](../research/oma-link-p1.md) is the first selected local
experimental profile. It does not establish a physical PAL/EOI interface,
change Target A framing or define OMA Fabric.
