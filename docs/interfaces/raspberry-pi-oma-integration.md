# Raspberry Pi + OMA integration drawing

Status: **Proposed**. Drawing OMA-INT-001 Rev A is an original logical integration sheet, not a wiring schematic, routing layout or manufacturing drawing. No physical Pi optical link has been tested.

The website Blueprint section defaults to [the editable SVG](../../visualization/public/blueprints/oma-pi-integration.svg). The existing CM5 IO Rev 2 mechanical PDF and its vector conversions remain separately selectable and unchanged.

The proposed path is a CM5/carrier digital stream → required electrical/protocol bridge → local OMA electro-optical adapter → two simplex polymer optical fibers → remote adapter and digital endpoint. The opposite fiber carries the reverse direction. CPU, memory, power and local control remain electrical. This does not provide transparent PCIe or DDR transport.

The HFBR-1521Z transmitter and HFBR-2521Z receiver are existing candidates in [the prototype BOM](../../hardware/prototype/bom/adapter.csv), whose datasheet references govern later electrical design. This drawing adds no new verified part specifications. The existing adapter uses a 5 V domain; direct connection to Pi GPIO is prohibited. Carrier documentation, electrical levels, polarity, rate, buffering, framing and power arrangements must be checked before assigning any pins. No pins are assigned here. Ground is required within each local electrical interface; the fiber carries neither power nor ground.

The bridge is a requirement, not implemented hardware. Optical budget closure, including short-link overdrive, remains required. Connector accessibility, thermal clearance and physical placement are not assessed by this logical sheet. Geometry is not to scale. No insertion loss, throughput, latency or energy measurements are implied.

Verification needed: official carrier pin/power review; bridge schematic and ERC; timing analysis; optical budget closure; bidirectional bench tests with error counting and repeatable recovery. Use enclosed optical components and the prototype safety procedures during laboratory work.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

## Board illustration sheets

OMA-INT-002 TOP and ISO add original blue technical line drawings of a CM5/carrier reference and a separate proposed OMA adapter. They deliberately use illustrative component placement and drawing units, not a verified Raspberry Pi layout or commercial CAD model. The user's Raspberry Pi 4 references establish the visual treatment only; these sheets retain the project's CM5 context. The optical arrows show local TX outward and local RX inward. No exact dimensions or pinouts may be inferred.

Regenerate both SVGs with `python3 visualization/scripts/build_board_blueprints.py`. The website retains the logical integration sheet and both original mechanical references as separate selections. Current SVG export downloads the selected vector sheet.
