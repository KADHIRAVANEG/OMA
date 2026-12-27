# CM5 thermal and host-service boundary

This is an offline carrier-design review for a future Target B host, not
a validated cooler specification, board temperature prediction or new
power measurement. The nominal printable fit gauge cannot establish
airflow or thermal performance.

## Primary references and the distinction to preserve

- Raspberry Pi [CM5 datasheet, RP-008180-DS-9, section 4.4](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-9-cm5-datasheet.pdf):
  module operating range -20 to +85 C, non-condensing; the
  BCM2712 has a protective clock reduction mechanism targeting a die
  temperature below 85 C. This is not an assurance of unthrottled service
  over that ambient range. The other board devices need their own
  thermal margins, even if the processor can slow itself down.
- Raspberry Pi [Thermal modelling of Raspberry Pi Compute Module 5, release 2, pp. 6-10](https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-009520-WP-1-Thermal%20modelling%20of%20Raspberry%20Pi%20Compute%20Module%205.pdf):
  identifies the processor junction temperature, top and bottom heat
  paths, individual material thermal conductivities and thicknesses,
  and airflow around both PCB and cooler. Its processor heat input
  is not the measured electrical power of both test hosts.
- [Raspberry Pi OS diagnostic command reference](https://www.raspberrypi.com/documentation/computers/os.html#vcgencmd)
  distinguishes internal temperature, current clock, present status
  and historical status bits; its Pi 5 PMIC ADC description omits
  attached loads directly powered from 5 V. Qualify actual installed
  CM5 firmware and supported commands before relying on these readings.

## Why the cooler contact model matters

The vendor white paper lists a nominal 0.5 mm pad (3 W/(m K)),
0.5 mm stainless heat spreader (15 W/(m K)) and 0.1 mm adhesive
(1 W/(m K)) in its upper stack. For a deliberately idealized one-dimensional
slab with uniform contact area A and all the same heat passing through
these layers in series,

    R_layer = t / (k A)
    R_area = sum(t / k) = 0.000300 m^2 K/W.

That subtotal excludes silicon, heat spreading, contact resistance,
the heatsink-to-air path, the bottom path and any local heat source.
For two hypothetical equal-area contact models (not dimensions of
the actual CM5 cooler) the corresponding sensitivity is:

| Uniform area | Upper-stack subtotal | Drop if exactly 5 W crosses this path |
| --- | ---: | ---: |
| 100 mm^2 | 3.0 K/W | 15.0 K |
| 200 mm^2 | 1.5 K/W | 7.5 K |

Five watts is an invented through-path heat rate, not a CM5 power
reading. Doubling the assumed contact area halves this narrow
one-dimensional subtotal; it does not halve the actual junction-to-air
resistance. A cooler can be geometrically installed yet have different
pad contact, compression or airflow. Do not use these numbers to size
a fan or to qualify temperatures; obtain the actual contact geometry,
material and boundary conditions first. A full thermal model must
account for heat spreading and distinct top and board paths, including
other heat sources, rather than adding series resistances for every
layer of both paths.

## Host performance evidence before interpreting link service

For each host and each future copper/fiber trial window, preserve
the module/carrier revision, firmware and OS, power configuration,
cooler/pad/case/fan identity and ambient conditions; record the workload
and CPU policy. Use a stable, independently defined warm-up and
observation window. Retain the actual command responses with timestamps
and run/boot provenance rather than replacing unsupported commands,
timeouts or malformed responses by zero.

If the installed platform supports the documented diagnostics, record
SoC temperature and clock along with throttle state before, throughout
and after the observation interval. Keep current bits (0-3) distinct
from the historical flags (16-19); qualify their persistence on the
installed firmware. Changes outside the selected window, polling gaps
and boot changes prevent localization. Example masks below are invented,
assuming the documented bits are supported and history persists
through the three observations in one unchanged boot.

| Pre-window | Last in-window | Post-window | Interpretation for planned fixed-service comparison |
| --- | --- | --- | --- |
| 0x0 | 0x40004 | 0x40000 | Throttling status observed; current status later clear does not erase it |
| 0x0 | 0x0 | 0x40000 | Newly recorded historical event; timing within versus after the workload window unresolved |
| 0x40000 | 0x40000 | 0x40000 | Pre-existing historical flag; a repeated event that clears before polling can be hidden |
| 0x0 | missing | 0x0 | Missing coverage, not a verified uninterrupted condition |

The same reasoning applies to all supported status flags, not merely
thermal throttling: current bit 2 alone does not identify the cause.
Historical bits are indicators, not durations, counts or corrective
power coefficients. Even all-zero samples cannot prove continuous
clock or temperature behavior. Do not deliberately change throttling
limits or reboot solely to manufacture a passing observation.

Record host offered and verified delivered useful work independently.
Any host performance restriction or unqualified diagnostic coverage
should withhold a matched fixed-service interpretation until reviewed;
never substitute an idle or underclocked run as the matched endpoint.
For exploratory complete implementation bundles, label the observed
host state and measured service rather than claiming a media-only
effect.

The existing planned Gigabit pilot measures both switches together
at their AC inputs, not either CM5 host. Host thermal telemetry is
a workload-validity diagnostic, not a contribution to that measured
energy numerator. A future board-level measurement needs a separately
declared whole-system or component power boundary, calibrated
instruments, independent thermal and electrical validation and a
reconciled payload denominator. No measured OMA temperature, wattage,
throughput or physical fit is established by this review.
