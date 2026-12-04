# Hardware source register — accessed 2026-12-04

Facts used below are extracted as engineering data; no manufacturer diagrams,
source code, PDFs or vendor CAD models are copied into this repository.

| ID | Verified source | Scope and conditions |
|---|---|---|
| HW-01 | [Broadcom AV02-1501EN, 2023-05-31](https://docs.broadcom.com/doc/AV02-1501EN) | pp.4–5 body/board layout; p.7 interface/conditions; pp.9–12 pinouts, 60-mA power and receiver limits |
| HW-02 | [Broadcom AV02-2657EN](https://docs.broadcom.com/doc/AV02-2657EN) | Published eval-kit guide; TTL/high-impedance bench method and known prior art |
| HW-03 | [TI SN75451B SLRS021E](https://www.ti.com/lit/ds/symlink/sn75451b.pdf) | p.3 pin mapping; p.4 rail/input limits; function table confirms idle-high behavior |
| HW-04 | [RECOM R-78E, rev.9/2025](https://recom-power.com/pdf/Innoline/R-78E-0.5.pdf) | 5-V/0.5-A module, 7–28-V input range, package/pin functions; typical regulation requires measurement |
| HW-05 | [Arduino Mega 2560 Rev3 official pinout](https://content.arduino.cc/assets/Pinout-Mega2560rev3_latest.pdf) | p.1 D18/TX1 PD3, D19/RX1 PD2, PB7/D13; no copying of board schematic/artwork |
| HW-06 | [KEMET exact part sheet](https://search.kemet.com/component-documentation/download/specsheet/C315C104K5R5TA) | 100-nF 50-V X7R, nominal lead spacing; fitted footprint review remains |
| HW-07 | [Kingbright WP710A10SGC](https://www.kingbrightusa.com/images/catalog/spec/wp710a10sgc.pdf) | Indicator part and electrical characteristics; no optical-link use |
| HW-08 | [YAGEO 51-ohm part listing](https://www.digikey.com/en/products/detail/yageo/CFR-50JB-52-51R/2402) | MPN/value/tolerance/power verified; current stock/price is not a procurement quote |
| HW-09 | [Panasonic FR family](https://mediap.industry.panasonic.eu/assets/imported/industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/RDF0000C1266.pdf) and distributor records | 10-uF 50-V candidate EEU-FR1H100; exact supplier drawing/availability review remains |

Fitted resistor/header/diode footprints remain procurement-review candidates.
The Samtec product page https://www.samtec.com/products/tsw-103-07-g-s confirms
the three-contact 2.54-mm header; its detailed drawing still needs fit review.
Vishay document 88746 confirms the SS14 Schottky SMA family and cathode band.
Review exact Samtec TSW-103-07-G-S drawing, Vishay SS14-E3/61T drawing and all fitted
passive drawings before release. Candidate MPNs are not invented measurements or
approved substitutions. A formal optical-I/O prior-art and patent review is not
complete. Published Broadcom evaluation hardware establishes that a simple TTL
optical adapter itself is prior art, not a claimed OMA invention.
