# CM5 carrier power and recovery readiness

Status: offline design review. The [mechanical J11 audit](../mechanical/CM5-USB-C-MATING.md)
does not establish power delivery, boot entry or signal isolation. This
note distinguishes two uses of the reference CM5IO connector so that
a future enclosure or carrier cannot pass its access review by checking
only the normal power cable.

## Reference interfaces and separate acceptance cases

| Mode | Reference source and data roles | Boot expectation | Independent evidence needed |
| --- | --- | --- | --- |
| Normal J11 | Compatible USB-C PSU; reference board supports negotiation at 5 V, 5 A | Intended configured boot medium | Actual cable and source capabilities, chosen load profile, rail waveform and boot identity |
| Recovery J11 | USB 2.0 host connection; host or powered hub supplies the board | USB boot path selected using the J2 recovery strap | Host data enumeration, actual available power under recovery load, rail waveform, recovery strap and boot timing |
| J8 or PoE HAT | Separate reference-board alternatives; not part of the selected non-PoE pilot | Not qualified by either J11 case | Source arbitration, isolation and selected operating conditions need independent review |

The mode distinction is grounded in the CM5IO datasheet sections 2.1,
3.3, 3.4 and 5.1. It applies to the stock reference carrier, not an
unreviewed custom circuit. Successful mechanical seating or USB device
enumeration cannot establish rail margin. A normal supply's rating is
not evidence of the recovery host-port current budget. A software
warning override cannot increase the supply capability. The sources
do not establish permission to connect alternative supplies concurrently.

Record the actual CM5 variant (eMMC or Lite), carrier revision, cable,
host/hub or PSU identity, attached loads, fan and peripheral configuration,
and the declared boot medium. A boot from an alternate medium does not
qualify access to the intended storage. Boot-mode evidence and any
subsequent storage-writing authorization are separate.

## Electrical boundary and bounded static rejection

The module's main 5 V inputs have a specified 4.75-5.25 V range in the
CM5 pin table. Section 3.1 describes the power-up dependencies:
external signal power is not to precede the active main rail;
the rail must rise monotonically; for USB boot the recovery strap
must be low within 2 ms of the main rail rise. PMIC enable and the
on-module peripheral supply sequence are further conditions.
The module's typical idle or operating current is not an inrush ceiling.

For a stationary, resistive feed with separate source and module datums,
use:

    V_module = V_source - I_load * R_loop

Here R_loop covers the supply and return path, not only the positive
conductor. V_source must be the voltage at the upstream datum under
the declared load. Do not include a voltage drop twice if the chosen
source datum is already downstream of it. With independent nonnegative
current and resistance bounds, the static lower limit is
V_source_lo - I_hi * R_hi and the upper limit is
V_source_hi - I_lo * R_lo. Use justified measurement and tolerance
bounds, not rated or nominal values substituted for actual load
conditions. This is a rectangular bound; correlated quantities may
require their own joint evidence.

| Synthetic source voltage (V) | Synthetic current (A) | Synthetic loop resistance (ohm) | Calculated module voltage (V) | Lower margin (V) |
| ---: | ---: | ---: | ---: | ---: |
| 5.000 | 0.5 | 0.120 | 4.940 | +0.190 |
| 4.930 | 1.5 | 0.120 | 4.750 | 0.000 |
| 4.930 | 1.6 | 0.120 | 4.738 | -0.012 |

These invented values illustrate sensitivity, not a specification for
any CM5, hub, cable or OMA load. Equality has no positive margin.
For example, bounds of [4.920, 4.940] V, [1.45, 1.55] A and
[0.110, 0.130] ohm give [4.7185, 4.7805] V. This straddles the
lower limit, so the static evidence cannot establish the required
margin even though the midpoint equals 4.750 V.
For a declared operating condition, a bounded interval wholly outside
the input envelope rejects that condition; an overlapping interval
withholds qualification. A wholly contained interval qualifies only
that static arithmetic bound, not the assembly. Load transients,
source current limiting, cable contact, supply startup, rail noise,
regulator sequencing and pre-power current through signal pins are
not represented by the resistive equation.

## Gates before a hardware bring-up result

1. Qualify the exact mechanical insertion and access separately for
   the normal PSU cable and the recovery data cable.
2. Define the loaded voltage reference at the module input and the
   applicable return reference; report instrument uncertainty and
   source/load identity. Keep both rail limits, transient minimum and
   maximum, start-up ordering and recovery strap evidence separate.
3. Review all external signal domains and possible partial-power paths
   (including a future optical engine's control/sideband connections).
   A reference schematic or an unpowered continuity check does not
   establish absence of powered-pin backfeed. Do not connect an
   independent second supply without a reviewed power-path design.
4. Record normal boot and recovery enumeration as distinct outcomes;
   retain failed or unobserved attempts. Successful enumeration supplies
   no calibrated voltage or current measurement and does not establish
   permission to write storage.
5. Preserve the [Target B pilot](target-b-cm5-ethernet-stage.md) boundary:
   both CM5 hosts remain separately powered and excluded from the
   two-switch AC-energy metric. A host-power experiment would be a
   different, explicitly declared measurement.

No hardware, source, cable or meter has been selected or characterized
for these cases. This is not a wiring procedure, boot command, flashing
authorization, PCB release or physical acceptance. The matched-link
simulation and existing board-fit geometry remain unchanged.

For a selected future PCIe optical endpoint, separately consider the
[reference M.2 local power allocation](CM5-M2-POWER-BOUNDARY.md); it
is a shared rail drawing from the same main supply, not a separate
PSU budget or a qualified recovery load.

## Primary references

- Raspberry Pi, [CM5IO datasheet RP-008182-DS-3](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf),
  Release 3, sections 2.1, 3.3, 3.4 and 5.1.
- Raspberry Pi, [CM5 datasheet RP-008180-DS-9](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-9-cm5-datasheet.pdf),
  build dated 17 December 2026, section 3.1 and specifications pin
  table (5 V input, nRPIBOOT, CC and PMIC enable).
- Raspberry Pi, [Compute Module hardware documentation, IO board setup](https://www.raspberrypi.com/documentation/computers/compute-module.html#set-up-the-io-board).
