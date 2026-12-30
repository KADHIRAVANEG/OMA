# CM5 external PCIe root-host evidence

A Linux boot, internal Ethernet service or any PCIe entry in a device
listing does not establish that the M.2 expansion host is available.
For the [host-attached optical Ethernet candidate](CM5-SFP-ENDPOINT-CANDIDATE.md),
host readiness is an independent prerequisite to endpoint qualification.
This source inspection complements the
[reference carrier signal map](CM5-M2-LANE-MAP.md), not a powered-board test.

## Root-host identity

The Raspberry Pi Linux source tree at commit
`ba32401d1a428be5a16e4900d03ec8334f8e5a42` defines two relevant
controller instances. The numbers below are source declarations, not
observed domain assignments or negotiated link speeds.

| Role | SoC node unit address | Declared domain | Declared lanes | CM5 source status |
| --- | --- | ---: | ---: | --- |
| External expansion, pcie1 | 1000110000 | 1 | 1 | Disabled |
| Internal RP1, pcie2 | 1000120000 | 2 | 4 | Enabled |

Both have a Gen 2 source speed ceiling in the base SoC definition.
The downstream SoC definition changes the external address windows
without enabling it. The common CM5 fragment enables the internal
controller and adds a quality-of-service property to the external
one without overriding its disabled status. CM5 Lite inherits the
common CM5 fragment; both CM5IO board entry points include the same
carrier fragment. The internal RP1 Ethernet node is enabled in the
common module source, making successful built-in Ethernet a
non-discriminating test for the external root.

The pinned carrier source associates the external root and its
downstream PCI node with a nominal 3.3 V fixed regulator. The enable
is RP1 GPIO 28, active high, and the declared startup delay is
20,000 microseconds. The top-level supply dependency is intended
to make the kernel probe the external controller after the RP1
controller so that the regulator is available. It does not enable
the external controller by itself. The delay is not a measured
power-good, reset, or reference-clock timing interval. Independent
rail and clock/reset checks remain required.

The shared override table maps both the `pciex1` and `nvme`
parameters to the external controller's state; the separate
`pciex1_gen` parameter selects a maximum speed. The NVMe-named
parameter does not identify a connected device as storage. The
[Raspberry Pi configuration and bootloader documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#raspberry-pi-connector-for-pcie)
uses this distinction for Raspberry Pi 5: enablement in the
operating-system configuration is separate from EEPROM probing for
boot. The pinned CM5 source establishes the two override mappings;
actual module firmware behavior requires separate confirmation. NVMe boot success is neither required
nor sufficient evidence for an Ethernet card intended for use
after boot from another medium.

## Qualification sequence and withholding rules

For later supervised hardware qualification, record the exact board
and module variant, image, boot firmware and effective device tree.
Boot from an independent system medium. Bind observations to the
controller address and topology rather than a bare bus number from
a different boot. Retain the following separate outcomes:

| Future observation | What it supports | What remains withheld |
| --- | --- | --- |
| Internal RP1 and built-in Ethernet present, external node disabled | Internal path only | External root, candidate NIC and optical service |
| External node enabled in active tree, host link absent or unobserved | Configuration intent | Link training and attached device |
| Host link observed, no identified downstream endpoint | Root-side link state | Intended NIC identity and driver |
| Device enumerated under the external root, no driver binding | Candidate device identity if IDs and topology agree | NIC service |
| Intended driver bound to identified external NIC | Host-side recognition | Module identity, optical carrier and independently received payload |
| Matched application service through the identified adapter | Service at the tested configuration | Energy and physical qualification without corresponding measurements |

All rows are prospective acceptance controls, not current observations.
An unavailable datum remains unknown, rather than a fabricated negative
or an automatic pass. Controller addresses and the declared domain are
useful for matching the active tree and PCI topology; they are not
substitutes for the actual link state and downstream device identifiers.
If a board uses an intervening bridge, record each relevant negotiated
hop separately. The exact card variant, one-lane compatibility and
driver discrepancy in the candidate review remain unresolved.
The supported CM5 host limit is still Gen 2 x1; no higher-speed
interface or transparent optical PCIe claim follows.

## Primary-source readback

The raw contents of the eight files below were retrieved at the same
Linux commit on 2026-12-30. SHA-256 values identify the inspected files,
not a built or installed device-tree binary. Review the board entry
points and the referenced fragments in their include order. No Linux
source is redistributed.

| Pinned source | SHA-256 |
| --- | --- |
| [Normal CM5IO board entry](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi-cm5-cm5io.dts) | `8c90bd9e9939d7d9c3d79985ed27509f5169a7b228ed64eed9a80a3ddf9791f5` |
| [Lite CM5IO board entry](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi-cm5l-cm5io.dts) | `fbe4d7c0a39ef06a9c978a71a5d448a7d2bdfcfaf3fae47f9d9931f55f7d2dab` |
| [Lite fragment](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi-cm5l.dtsi) | `f00fe59e073d5e9549d3ebb1bdf2b1195b935091422b58a46b1423f0f3189264` |
| [Common CM5 fragment](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi-cm5.dtsi#L107-L169) | `e4461b45b06aeeb3b33ec3e72460b00e4114fb2b8f47fdd771e13d1a557fc7c1` |
| [Base SoC controllers](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712.dtsi#L552-L627) | `55e90e6c4da17a107ebaa631e145421b0ffbb84e0bd460acb377cfe225749a2f` |
| [Downstream SoC changes](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-ds.dtsi#L384-L394) | `4f26f251001f9b6fdaff56e933451160915fb0f7a17b1bad9e386101f278b081` |
| [CM5IO regulator and dependency](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi-cm5io.dtsi#L3-L34) | `c580498eca53ea01659d0792dd61a2f2e958b1e6e0d2a9559626cc25538fafba` |
| [Shared override mapping](https://github.com/raspberrypi/linux/blob/ba32401d1a428be5a16e4900d03ec8334f8e5a42/arch/arm64/boot/dts/broadcom/bcm2712-rpi.dtsi#L228-L267) | `6d09493a2912d8e616d2dbefe49892591023fb7d47ab08c61cb741da4fc681f0` |

No device-tree binary was built or booted; no endpoint, hardware
state or traffic was observed. The original switched pilot,
firmware, board and frozen matched-link results are unchanged.
