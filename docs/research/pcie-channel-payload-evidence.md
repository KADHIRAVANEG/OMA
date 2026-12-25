# Processor-to-accelerator links: channel allocation and payload accounting

The frozen OMA benchmark's 32 Gb/s raw rate per direction is a hypothetical
study input, not a PCIe implementation or a qualified bridge to the host.
Two first-party engineering documents illustrate why choosing the same
raw rate does not supply either a route-loss budget or useful throughput.

## Do not apply a complete link budget to the board route

[PCI-SIG Cabling webinar, 11 July 2024, slides 4, 15-16](https://pcisig.com/sites/default/files/files/PCI-SIG%20Cabling%20Webinar_FINAL.pdf)
describes generation 5 NRZ at 32 GT/s and generation 6 PAM4 at 64 GT/s,
both with 16 GHz Nyquist frequency. Its example channel allocation
splits the full pad-to-pad loss into Root Complex (RC), Add-in Card
(AIC) and system interconnect portions. Express the shown loss magnitudes
as positive dB attenuation, not the negative transmission ordinate:

| Webinar example | Pad-to-pad allowance | RC allocation | AIC allocation | System allocation |
| --- | ---: | ---: | ---: | ---: |
| PCIe 5.0 | 36 | 9 | 9.5 | 17.5 |
| PCIe 6.0 | 32 | 8 | 8.5 | 15.5 |

These are a dated engineering allocation example, not OMA loss coefficients
or universal board-route specifications. For a purely invented 18 dB system
route, comparing it directly against either full allowance would give a
misleading pass. Adding the RC and AIC allocations gives 36.5 and 34.5 dB
respectively; the hypothetical route exceeds the system allocation by
0.5 dB and 2.5 dB. This arithmetic holds other terms fixed as shown, and
does not prove that a different component arrangement cannot reallocate
loss. The reference planes and complete link must be verified before
interpreting the [electrical profile evidence](electrical-link-profile-evidence.md).
Reflection, crosstalk, skew, equalization, timing and actual error/service
qualification remain independent of the scalar gate.

## Raw bandwidth is not the accelerator's useful payload rate

The [PCI-SIG generation 5 rate FAQ](https://pcisig.com/what-bit-rates-does-pcie-50-specification-support-and-how-does-it-compare-prior-pcie-generations)
identifies 32 Gb/s raw per lane per direction. The webinar describes
128b/130b encoding at this rate. Pure encoding arithmetic at x1 gives
31.507692 Gb/s in one direction before transaction, flow-control and
other overhead. At x8 the same number in GB/s is an encoding-only
ceiling, not the raw 32 GB/s or a measured memory-copy result.

[Intel's Multiple GPU evaluation guide, Sept 2025, document 863931-1.0,
§5.1/Figs. 11-12](https://cdrdv2-public.intel.com/863931/863931_Platform%20Evaluation%20Guide%20for%20Multi-ARC%20Solution_Rev1p0.pdf#page=20)
illustrates a B60 Pro with Gen5 x8. Its explicit accounting assumption
of 64 useful bytes for 20 bytes of header overhead yields approximately
24 GB/s directional throughput after line coding. It also reports
example device-to-host and host-to-device transfer observations about
22.74 and 27.58 GB/s respectively. The second exceeds the conditional
64/84 model, which is not a universal bound for different transaction
sizes and directions. The guide explains that read/write direction,
maximum request and payload sizes and platform coherency influence the
test; no matched copper/optical energy observation is supplied.

At 64 Gb/s raw, the [PCI-SIG white paper by Das Sharma, pp. 4-5](https://pcisig.com/sites/default/files/The%20Evolution%20of%20the%20PCI%20Express%20Specification%20On%20its%20Sixth%20Generation%20Third%20Decade%20and%20Still%20Going%20Strong_Contributed%20Article.pdf#page=5)
describes the 256-byte FLIT organization, with 236 bytes of transaction
region, plus six link-layer, eight CRC and six FEC bytes. The transaction
region has a 236/256 fraction, giving at most 59 Gb/s per lane of
transaction-region bytes before transaction headers and unused space,
flow control or replay. It is not 59 Gb/s of unique application data or
a model for a 32 Gb/s NRZ link. [FEC error clustering](fec-error-clustering.md)
separates raw error counts from actual decoding and delivered service.

Under the Intel guide's example assumption only, the raw-to-payload
fraction is (128/130)*(64/84), about 0.75018, rather than the frozen
OMA model's assumed 0.90. For 32 Gb/s per direction and hypothetically
identical direction profiles, this is at most about 48.0117 Gb/s combined
under that restricted arithmetic, instead of the OMA model's 57.6 Gb/s.
Neither is a measured throughput, and the example does not justify
changing the current hypothesis. A later comparison must match unique
accepted payload volumes, direction-specific traffic, packet sizes and
error/replay accounting before using energy per bit.

These public documents are research sources about supported electrical
architectures, not permission to implement a transparent OMA PCIe tunnel.
Actual endpoints, bridges, lane training, clocking, protocol conformance,
optical interface and calibrated physical evidence are still absent.
No board, GPU, optical or PCIe experiment was conducted for this note.
