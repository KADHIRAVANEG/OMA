# CM5 M.2 Ethernet endpoint candidate

Status: primary-source feasibility screen, not a selected or qualified
assembly. The original [switched Gigabit experiment](target-b-cm5-ethernet-stage.md)
remains unchanged; this is a possible later host-attached optical
Ethernet arm. It is not transparent PCIe over fiber.

## An actual endpoint, not a bare optical engine

The Innodisk EGPL-G1F1 is an example of a commercial PCIe network
adapter with a separate cabled SFP board. The manufacturer's 2025
datasheet identifies an Intel I210-IS controller, one Gigabit Ethernet
port, and B+M-key cards in 2242 (W2) and 2280 (W1) lengths.
The card lengths correspond to two of the four CM5IO
[retention positions](../mechanical/CM5-M2-RETENTION.md).
That correspondence is necessary, not a fit or operating guarantee.

Intel specifies the controller as PCIe 2.1 at 2.5 GT/s, single lane
(see the Intel reference design) with a single 1 Gb/s SerDes/SGMII
network interface. The nominal CM5 host can run a Gen 2 single lane;
a direct link to this controller cannot be assumed to run at the host
ceiling. With 8b/10b encoding the controller-side serial ceiling is
2.0 Gb/s decoded in each direction, before transaction overhead.
The Ethernet port itself imposes a further 1 Gb/s directional
service ceiling before Ethernet/application overhead. Neither ceiling
establishes packet-rate capability, actual negotiated speed, or
transport goodput. The separate EGPL-T2F1 10 GbE product specifies
Gen 3 x4; that interface is not provided by CM5IO. Even if it could
downtrain, the host's supported 4 Gb/s decoded directional limit
rules out transparent sustained 10 Gb/s host-originated delivery.
Do not substitute an unsupported Gen 3 host mode.

## A documentation conflict matters before selection

Innodisk lists Linux driver "igc" for the I210-IS product. This is
inconsistent with upstream Linux v6.12: its igb PCI match table
includes I210 copper, fiber, SerDes and SGMII device identifiers;
its igc table instead covers the I225/I226 family and related parts.
This is evidence of a conflicting driver claim, not an observation
of a bad shipment or a working CM5 driver. Expect igb for the stated
controller family, but identify the actual device and subsystem ID
before relying on any driver. Do not force-bind a device, substitute
an NVM image, or assume a driver build for the chosen Arm64 OS merely
because a Linux driver exists.

## Physical and power gates

| Boundary | Candidate evidence | Still needed |
| --- | --- | --- |
| Main card | 22 x 42 x 3.75 mm (W2) or 22 x 80 x 3.75 mm (W1), nominal product dimensions | Installed top/bottom clearance, mating, retainer and cable exit |
| SFP daughter assembly | 60 x 67 x 14.95 mm, nominal product dimensions | Independent supports, bracket, cable service envelope, plugged transceiver/fiber clearance |
| Local rail | 1.66 W maximum listed at 3.3 V, 502.2 mA listed | Clarify whether inserted optic and daughter loads are included, peak/startup/inrush; qualify host rail |
| Boot | The carrier's single M.2 slot would be occupied | Separate boot media, eMMC or CM5Lite microSD, plus recovery path |
| Medium | Manufacturer names SX/LX and direct-attached copper | Exact approved transceivers, electrical and optical endpoint compatibility, link partner, losses |

The vendor's three-dimensional envelope omits installed reference-plane
clearance and connector handling. No dimension is added to the original
print gauge. The 1.66 W listing is not a CM5 AC load, a measured
energy cost or justification to subtract the controller's standalone
power. The [shared M.2 power review](CM5-M2-POWER-BOUNDARY.md) applies.
For any future comparison, distinguish an approved copper SFP mode
from direct-attached copper and the carrier's native RJ45 path; each
has different endpoints or media. Do not assume support for a
1000BASE-T copper SFP from a generic copper claim.

After actual assembly and operator authorization, the evidence gate
would record the boot medium, OS/kernel, adapter revision, PCI
vendor/device/subsystem IDs, negotiated speed and width, bound driver,
SFP identity, negotiated Ethernet speed/duplex and service on independent
receive records. A missing link, unresolved driver discrepancy or
unverified supply/clearance keeps readiness open. PCI enumeration alone
is not service validation. For energy comparisons, keep a separately
declared paired whole-host measurement boundary; the existing switch-only
AC data cannot establish this endpoint's contribution.

No part acquisition, installed device, negotiated link, measurement,
manufacturing release or interoperability has been established. This
screen does not change the 32 Gb/s matched-link model or its benchmark.

## Primary references

- Innodisk, [EGPL-G1F1 datasheet](https://www.innodisk.com/upload/file/egpl-g1f1_datasheet.pdf),
  footer 2025, specifications, ordering and mechanical drawings.
- Innodisk, [EGPL-T2F1 product specification](https://www.innodisk.com/en/products/networking/lan/egpl-t2f1).
- Intel, [I210-IS controller specifications](https://www.intel.com/content/www/us/en/products/sku/64401/intel-ethernet-controller-i210is/specifications.html)
  and [I210-AS/IS reference design](https://cdrdv2-public.intel.com/490116/i210-is-reference-design-schematic.pdf),
  sheet 1 host interface note.
- Linux v6.12, [igb PCI device table](https://github.com/torvalds/linux/blob/v6.12/drivers/net/ethernet/intel/igb/igb_main.c)
  and [igc PCI device table](https://github.com/torvalds/linux/blob/v6.12/drivers/net/ethernet/intel/igc/igc_main.c).
- Raspberry Pi, [CM5IO datasheet RP-008182-DS-3](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf),
  sections 4.1, 4.3 and 5.1.
- PCI-SIG, [Gen 2 and Gen 3 signaling and encoding FAQ](https://pcisig.com/how-does-pcie-30-8gts-double-pcie-20-5gts-bit-rate).
