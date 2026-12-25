# Prior art and evidence boundaries

This milestone implements generic propagation, power-loss budgeting, WDM capacity
accounting and graph models. It does not establish architectural novelty.
Optical transport, electro-optical conversion, WDM and conventional PCB electrical
routing are established technology categories; their board-level realization and
processor integration in OMA are proposed and unverified.

No academic citation or DOI is invented. The bibliography contains explicit
reference TODOs pending primary-source verification. Do not use these placeholders
as evidence for numerical inputs or comparative claims. A follow-up review must
record publication, authors, date, persistent link, accessed date, relevant page,
measured conditions and permission status. Compare board-level optical interconnects,
co-packaged optics and optical I/O without claiming all are interchangeable.

User-supplied visual references guided only general spatial presentation. They
are not copied into repository assets, used as CAD sources or treated as hardware
validation. Their authorship and reuse permissions are not established here.

## Recent microLED link architecture

[MOSAIC (SIGCOMM 2025)](adaptive-idle-break-even.md) gives a concrete
prior-art and measurement-boundary review plus separate, reproducible
idle-transition sensitivity controls. It is not a calibration source
for the fixed-profile matched-link model.

## Optical switch power accounting

[Recent modeled and measured optical-switch studies](optical-power-boundaries.md)
illustrate how transceiver/SerDes savings differ from whole-switch savings.
Their accounting boundaries motivate the planned matched-service measurement,
not a numerical OMA calibration.

## Equipment-level energy benchmarks

[Workload weights and the energy-comparison boundary](workload-energy-boundary.md)
reviews ITU-T L.1310 (2024) and explains why a maximum-throughput index
cannot substitute for energy at a common delivered workload.

## Contribution and falsification boundary

[Contribution discriminator](contribution-discriminator.md) connects
published electrical/optical comparisons to the frozen benchmark and names
an independent paired-service result needed to make a physical claim.

## Board-scale optical PCB demonstrations

[Board-level optical link evidence](board-optics-evidence-boundaries.md)
compares historical and more recent primary demonstrations and separates
installed channel capacity, qualified line rate, delivered service and
energy boundary. No reported number is applied as an OMA calibration.

## Electrical link profile and shared clock evidence

[Electrical link qualification by active PHY profile](electrical-link-profile-evidence.md)
compares measured same-rate equalization controls and shared clock power
accounting at a different symbol-equivalent profile. These are independent
electrical demonstrations, not an OMA calibration or optical comparison.

## Forward-error-correction evidence boundary

[Equal pre-FEC bit errors and symbol clustering](fec-error-clustering.md)
uses exact synthetic logical codeword masks to distinguish raw bit errors,
error-only correction radius and actual delivered service. No PHY/FEC
implementation or OMA hardware result is claimed.

## PCIe channel allocation and useful throughput

[Processor-to-accelerator reference-plane and payload evidence](pcie-channel-payload-evidence.md)
documents published PCI-SIG system allocations and an Intel GPU benchmark
accounting example. These explain why the hypothetical 32 Gb/s model
cannot be treated as an implemented PCIe profile or a measured payload rate.
