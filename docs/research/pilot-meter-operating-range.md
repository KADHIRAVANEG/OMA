# First Gigabit session: check where the meter accuracy applies

A meter can produce a plausible, timestamped watt reading outside the
conditions for its active-power or active-energy accuracy. Before treating an
offered meter as suitable, obtain the exact instrument and sensor, range
selection and calibration record. Find the relevant **W and Wh** specifications,
not the display resolution, apparent-power row or the current probe's
measurement range.

For scale, the [Cisco Catalyst 1200 datasheet, Table 2](https://www.cisco.com/c/en/us/products/collateral/switches/catalyst-1200-series-switches/nb-06-cat1200-ser-data-sheet-cte-en.html)
gives 4.4 W idle and 11 W worst-case system consumption at 220 V for one
C1200-16T-2G. Adding two switches on a common input and assuming combined true
power factor of 0.5–1 gives the following illustration, using
current = active power / (RMS voltage × true power factor):

| Datasheet scenario | Two-switch power | Illustrative RMS current |
| --- | ---: | ---: |
| Idle | 8.8 W | 40–80 mA |
| System worst-case row | 22 W | 100–200 mA |

These are planning examples, not a surveyed load range, a substitute for
actual current/PF, or a prediction of the difference between media.

## Why a displayed value is not enough

The [Fluke 1736/1738 manual, i40s-EL specifications](https://media.fluke.com/ebb2812d-edf3-453e-8551-b10800c1312b_original%20file.pdf#page=81)
lists measurement from 40 mA on the probe's 4 A range. The
[logger datasheet, p. 4](https://media.fluke.com/99ed1fa5-79ff-4b70-9798-b10600814f26_original%20file.pdf#page=4)
lists an intrinsic active-power/energy row for PF ≥0.99 and reference
conditions including sinusoidal input at unity PF and current **above** 10%
of range. On 4 A that current floor is strictly above 400 mA. A displayed
reading between 40 and 200 mA does not establish that the quoted accuracy
applies. This is an example of rejecting an unsupported accuracy claim, not
a finding that a particular instrument failed or a recommendation to buy one.

The offline `oma.meter_operating_screen` helper checks only a stated row's
current and PF bounds, in microamperes and parts per million. Use conservative
bounds for the whole accepted window, not a single display reading; if the
interval straddles a cutoff or one input is unknown, do not count it as
inside. Even a pass does not establish the waveform, range/status, voltage,
environment, integration behavior or uncertainty for the paired result.

For the actual offer, record those remaining conditions and request a sample
timestamped export that identifies range and invalid/overloaded windows.
If published coverage is absent, require independent traceable support at the
intended operating point before using the data to rank media. Check the
[reconnect control](pilot-reconnect-readiness.md) and the planned detectable
difference separately: repeatability alone cannot establish measurement
accuracy. If the meter cannot be qualified, keep the run as a rehearsal.
No meter or switch was tested for this note.

## When a range changes during the accepted window

Prefer a suitable fixed range during the first rehearsal. If a record changes
range, retain the interval during which each range was in effect, together
with the load bounds and the meter/channel/session identity. A status
snapshot at a polling timestamp is not evidence of the range throughout the
surrounding interval. If a transition has unknown timing or measurement
support, leave that part of the window unresolved.

In an invented example, a 300 mA interval followed by an equally long 600 mA
interval averages 450 mA as a simple time average of the two current
values. That average clears a 400 mA floor, but applying the same accuracy
row to the first interval would be wrong. A separately documented lower
range for the first interval could change the result; it must be witnessed,
not inferred from the load. This example is not an aggregate RMS calculation
or a specification for a particular meter.

`oma.meter_range_history.screen_range_history` uses half-open intervals on
one common clock and reports gaps, unidentified rows, ranges that cannot
cover the load, and ambiguous bounds separately. Its supports must already
be aligned to the accepted window; the code does not expand instantaneous
samples, assume transition duration, or resize an energy aperture.
A complete current/PF screen still says nothing about transition
substitution, missing energy, or agreement between the two media. Follow the
[separate integration provenance check](pilot-meter-integration-provenance.md)
before using such a run for an energy comparison.
