# CM5 M.2 local power allocation

**Source-backed static screening only.** The host carrier has not
been powered or measured. No optical endpoint load has been selected.
Do not interpret component ratings as available connector current or a
qualified optical bridge.

## Reference source and scope

The official CM5IO revision 2 design archive (pinned SHA-256
`48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`)
contains the PCIe-M2 schematic and board layout. Independent net and
component-field review identifies:

| Reference | Evidence boundary |
| --- | --- |
| U8 AP3441SHE-7B | Local buck from the carrier main 5 V rail; EN is the CM5 PCIe power-enable signal, and PG is not connected in the reference PCB. |
| L1 SRP5030CC-2R2M | 2.2 uH nominal, feeds the local 3.3 V domain. |
| R15, R16 | 10 kohm and 2.2 kohm, both 1%, form the voltage-sense divider. |
| J4, U7 and D3 | The card supply, local 32.768 kHz clock and indicator share the local 3.3 V domain. The complete rail load is not only the add-in card. |
| C14-C17 | Four nominal 10 uF output ceramics; actual effective capacitance under bias/temperature and transient load are not established. |

Verification uses component identity and net connectivity, not a new
schematic, circuit release or actual assembled part inspection. The
component reference [Diodes AP3441/L, DS39754 rev. 3-2](https://www.diodes.com/datasheet/download/AP3441.pdf)
states 3 A maximum output for the regulator and distinguishes the L
variant's latch-off behavior. The actual reference field is AP3441
without the L suffix. Do not borrow L-only latch-off conditions or
treat an unconnected PG as a measured rail-valid indication. The
[Bourns SRP5030CC specification](https://www.bourns.com/docs/product-datasheets/SRP5030CC.pdf)
lists the 2.2 uH part with 20% inductance tolerance, 7 A typical
temperature-rise current and 8 A typical saturation current. Those
different component test conditions do not authorize a 7 A rail.

## Independently bounded ideal feedback ratio

With regulation established, ignoring leakage, temperature changes,
line/load error, ripple and other implementation effects, the ideal
divider relation is

    Vout = Vfb * (1 + Rtop / Rbottom)

The datasheet electrical table (page 5, default 25 C, 5 V input,
2.5 V output unless specified) gives 0.591/0.600/0.609 V feedback.
Using the independently declared 1% resistor box yields nominal
3.3272727 V and an illustrative static interval [3.2241683, 3.4331047] V.
The min uses low reference and top resistor with high bottom resistor;
the max reverses the corners. Positive values make the extrema
monotone. This is a sensitivity calculation with stated component
values and test conditions, not a guaranteed CM5IO connector voltage
range, an M.2 compliance verdict or an as-built rail calibration.
Bias, leakage, grade/temperature, feedback layout, DC resistance,
startup and load transients must be qualified before acceptance.

A second reference is the main supply boundary, not just the local
converter. The [official CM5IO documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html#compute-module-5-io-board)
distinguishes 5 V/3 A and 5 V/5 A normal-input modes. At an invented
3.3 V aggregate local-rail current of 3 A, its nominal DC output is
9.9 W. This is a component-scale illustrative load, not an allowed
card load. With a 15 W upstream power allocation, the remaining power
for all other loads is at most 5.1 W even at impossible-to-exceed
unity conversion efficiency; an assumed 80% efficiency lowers that
remaining budget to 2.625 W. Under a nominal 25 W allocation the same
arithmetic gives 15.1 W and 12.625 W respectively. Neither efficiency,
available input nor the other host loads were measured; connector,
source and transient limits may be tighter. The entire input
allocation cannot also be assigned to the optical card.

Reproduce the exact component-box and power-accounting controls with
`pytest -q tests/test_cm5_m2_power_boundary.py`. No physical results
or new hardware settings are produced. A measured loaded rail and
return reference, actual installed variant, startup/current waveform
and a qualified host plus endpoint load profile are required before
any quantitative power-margin verdict.

The [normal versus recovery power review](CM5-POWER-RECOVERY.md)
remains independent. Do not allocate a normal PSU's rating to
a recovery host. The switch-only AC-energy pilot excludes both CM5
hosts, so this reference-rail feasibility note does not modify its
energy numerator or the frozen matched-link simulation.
