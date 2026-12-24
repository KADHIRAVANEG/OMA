# Optional energy check with an independent reference

Power accuracy in watts and the integrity of the accumulated watt-hours
are separate questions. Before using an unfamiliar export as evidence,
have the lab assess both on a suitable range, at representative low
current, voltage, true power factor and waveform. Keep a sample export
with timestamps, integration boundaries and range/status. A headline
watts floor or agreement between two fields of the same instrument does
not independently check the energy.

If lab staff can supply an independently bounded reference, compare the
meter's reported net increase in imported energy against the reference
over the same witnessed interval. A reference may cover several power
levels, but its bounds must cover each complete span, including any
transition if appropriate. Keep calibration evidence, clock alignment
and the power/energy reference boundary with the source files. The
offline check will not infer a stable load from snapshots or repair
gaps. Do not use the tested meter's own watt rows as the reference.

## Synthetic example

The invented reference spans 200 s at 4.00 ±0.01 W and 400 s at
10.00 ±0.01 W, totaling 4,794–4,806 J. Giving those levels equal
weight by mistake produces 4,200 J, outside an illustrative ±6 J
discrepancy budget. A 4,800 J indication falls within it, using the stated
reference bounds; 4,805 J makes the decision unresolved. The two durations
and the budget are illustrative, not instrument specifications or
a recommendation for lab settings.

`oma.meter_transfer_check.check_transfer` compares reported minus
reference energy as an interval, taking opposite corners. It uses
active power in µW and interval times in µs, giving pJ without rounding.
Run the examples with `python -m pytest -q tests/test_meter_transfer_check.py`.

This is a scoped check of that instrument and export at the tested
conditions, not a calibration certificate or a proof of accuracy at
every load. Use a separately justified error budget, and still complete
the same-medium reconnect control before comparing copper and fiber.
If the lab cannot provide an adequate meter or traceable evidence,
label the session a service rehearsal. No instrument, calibration service,
or switch has been tested here.

## Aggregate agreement does not establish agreement at each operating point

The total can pass while errors at separate power levels cancel. For a
strictly illustrative monotone meter response, connect the following
true/indicated values linearly: 6.0/6.0, 6.7/6.81, 7.3/7.19, 8.0/8.0
and 10.0/10.0 W. Every segment has a positive slope, yet exact checks
at 6, 8 and 10 W do not establish the intervening response.

| Independently witnessed plateau | Reference energy (J) | Indicated energy (J) | Signed error (J) |
| --- | ---: | ---: | ---: |
| 100 s at 6.7 W | 670 | 681 | +11 |
| 100 s at 7.3 W | 730 | 719 | -11 |
| Combined fixture | 1400 | 1400 | 0 |

The existing transfer checker correctly admits the total under an
invented ±5 J budget and rejects each individually supplied span under
the same illustrative per-span budget. It does not infer individual energy
from the combined total. Replay
`pytest -q tests/test_meter_transfer_check.py -k aggregate`.

In a separate equal-delivered-rate example, comparing 8.0 W with
7.3 W gives 8.75% savings, but the invented indicated 7.19 W gives
10.125%. Aggregate agreement in the fixture could therefore conceal
a wrong practical-saving decision, even though the strict direction
agrees. These are neither measured values nor a candidate meter model.

[NIST's guidance on instrument control for linear calibration](https://www.itl.nist.gov/div898/handbook/mpc/section3/mpc37.htm)
addresses maintaining an established linear calibration, not assuming
linearity from finitely many successful checks. If a suitable reference
is available, preserve independently bounded spans at intended operating
points and the actual voltage, current, power factor, waveform and range.
Keep a successful aggregate check scoped to its aggregate. Do not narrow
the paired uncertainty bounds or infer a shared gain without independently
justified evidence.
