# CM5IO Rev 2 mechanical fit check

- [1:1 print blueprint (PDF)](OMA-CM5-R2-PRINT-BLUEPRINT.pdf): a full-scale flat check on page 1, dimensions and hole IDs on page 2.
- [Fit-plate STL](../../cad/cm5-fit/oma-cm5io-r2-fit.stl): the canonical 160 × 90 × 1.6 mm plate, with nominal Ø2.7 mm clearances. [Source and CAD notes](../../cad/cm5-fit/README.md).

Start with the paper check. Print page 1 on A4 landscape at **Actual size / 100%**, not Fit to page. Measure the 50 mm square in both directions before checking the outline. Do not mirror it or use it as a drill jig. On page 2, holes **3, 4, 7 and 8** are the stock case mounting pattern (121.5 × 69 mm); **1, 2, 5 and 6** are the HAT accessory pattern (58 × 49 mm).

If printing the STL, import it in millimetres at 100%, lay it flat and measure the finished holes. Do not scale the whole plate to correct hole shrinkage. The drawing and STL check the bare outline and holes only. They do not verify port access, cable clearance, cooler or fan clearance, physical fit, or electronics. They are not PCB fabrication files.

[Official CM5IO case documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html#case-versions)
