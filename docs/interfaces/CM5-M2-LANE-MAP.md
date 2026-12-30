# CM5IO revision 2 M.2 host attachment boundary

This is a readback of the reference carrier, not a proposed OMA PCB or
a measured link. The [official CM5IO archive](https://pip.raspberrypi.com/categories/1098-cm5)
used by the [M.2 power review](CM5-M2-POWER-BOUNDARY.md) has SHA-256
`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`.
The KiCad 10.0.8 XML netlist exported from its root `CM5IO.kicad_sch`
and pad-net readback from `CM5IO.kicad_pcb` independently agree on
all nine selected Module1/J4 signal connections.

| Function | Module1 pin | J4 pin / function | Reference net suffix |
| --- | ---: | --- | --- |
| Host to card data, negative | 124 | 49 PERp0 | PCIE_TX_N |
| Host to card data, positive | 122 | 47 PERn0 | PCIE_TX_P |
| Card to host data, negative at host | 118 | 43 PETp0 | PCIE_RX_N |
| Card to host data, positive at host | 116 | 41 PETn0 | PCIE_RX_P |
| Host reference clock, positive | 110 | 55 REFCLKp | PCIE_CLK_P |
| Host reference clock, negative | 112 | 53 REFCLKn | PCIE_CLK_N |
| Reset | 109 | 50 PERST# | PCIE_nRST |
| Clock request | 102 | 52 CLKREQ# | PCIE_nCLKREQ |
| Wake | 104 | 54 PEWAKE# | PCIE_nWAKE |

Every listed net is under the `/CM5_HighSpeed/` hierarchy. The six
differential conductors are on the named 90R net class in the schematic
export. Both data pairs cross polarity within their own direction;
neither data pair changes from transmit to receive due merely to
that inversion. The reference clock pair is not crossed. Net-class
membership is not a measured 90-ohm differential impedance or
a signal-integrity result. This readback agrees with Figure 6 of the
[CM5IO datasheet, release 3](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS-3-cm5io-datasheet.pdf#page=15);
the drawing's own title block is Rev 1, so the independent native
archive readback supplies the revision 2 evidence.

For the host-to-card path CM5 contains the transmitter coupling
capacitors. The returning path depends on coupling at the other
transmitter. Verify the exact card or bridge rather than infer its
coupling from connector keying. The [CM5 module datasheet, sections
2.3-2.3.2 and pin table](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-9-cm5-datasheet.pdf?disposition=inline#page=9)
describes permitted data-pair inversion, the clock-request and reset
requirements, and lack of current software wake support. Do not
extend the data inversion statement to the clock, or infer functional
wake support from the routed pin. Local power enable, clock and
reset still require independent qualification.

To repeat the review, obtain the pinned archive, verify its hash,
extract the original design and export:

```sh
kicad-cli sch export netlist --format kicadxml -o cm5io.xml CM5IO.kicad_sch
```

Compare the XML net nodes whose references are Module1 and J4 with
the same reference/pad number/net entries in the PCB. Use the entire
hierarchical net name, not a substring or only the pad number.
The nine pairs above matched in both files; no source archive or
vendor design files are redistributed here.

## Consequence for the optical Ethernet candidate

The stock carrier provides one external data lane. Innodisk's
[selection guide, printed page 58 / PDF page 60](https://www.innodisk.com/upload/file/innodisk_selection_guide_en.pdf#page=60)
lists the **single-SFP** EGPL-G1F1-W1 and -W2 under a PCI Express
2 x2 board interface. Its [model datasheet](https://www.innodisk.com/upload/file/egpl-g1f1_datasheet.pdf)
only specifies PCI Express without width. The identified I210-IS
controller family is specified at 2.5 GT/s x1 in the
[Intel I210 datasheet, sections 3.1.6.1-3.1.6.2](https://cdrdv2-public.intel.com/333016/333016%20-%20I210_Datasheet_v_3_7.pdf#page=50).
An indexed manufacturer table is the basis for the board catalog
claim; the exact board's circuit is not available in this review.

This is an unresolved board-versus-silicon specification boundary.
It does not prove that the card is incompatible, or that the catalog
is incorrect. Before selection, require exact board revision and
confirmed one-lane host operation, including whether socket lane 0
connects directly to the I210-IS or through an intervening bridge.
For a verified direct connection, 2.5 GT/s x1 is the controller
ceiling, not failure to achieve the host's 5 GT/s x1 ceiling. If a
bridge exists, record the separate negotiated states. Neither a
single SFP connector nor a mechanically compatible key establishes
lane support. This gate is separate from the
[driver and module identity discrepancies](CM5-SFP-ENDPOINT-CANDIDATE.md).

The later bench must separately establish link topology, device
identity and actual delivered Ethernet service. No card has been
chosen, purchased, powered, or qualified; no schematic, board,
firmware, optical measurement or matched-link result was changed.
