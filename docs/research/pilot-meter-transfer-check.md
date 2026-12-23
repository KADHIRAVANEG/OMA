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
