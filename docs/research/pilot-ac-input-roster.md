# Record which AC inputs the meter actually includes

For the first Gigabit comparison the declared energy boundary is the
combined AC supply to two switches, not the whole workbench. An unchanged
meter name does not establish that both inputs stayed in scope. A host
charger on the same metered branch or a switch feed bypassing the meter
can invalidate the comparison even if the meter file has no gaps.

Fill the following record before using any energy total. Use project
aliases in shared records and keep identifying photos or serials in
the lab record. Have lab staff verify the physical arrangement.

| Item | Freeze before the session | Verify for each accepted window |
| --- | --- | --- |
| Meter | Instrument alias, exact channel and measurement point | Same channel and point; bind to meter export and clock epoch |
| Switch feeds | One input alias for each of the two identified switches | Both inputs included continuously |
| Other loads | Declared scope of any strip or distribution gear; no unrelated metered input | No host, charger, analyzer, or other added load; absence must be witnessed |
| Record | Capture ID, planned witness, and acceptance rule | Actual scope interval, source evidence, and any departures or uncertainty |

An unobserved feed or change is not a confirmed absence. Record extra
power adapters, powered inline devices, or peripheral PoE loads separately.
An AC input roster does not exclude a downstream PoE change, demonstrate
electrical safety, validate metering accuracy, or establish optical
energy savings.

The offline `oma.pilot_ac_roster.check_ac_roster` works on **complete**
roster observations only. A contradictory interval takes priority even if
another record claims the expected arrangement. Partial or absent matching
coverage is unresolved; do not fill it with a repeated boundary label.
The tests in `tests/test_pilot_ac_roster.py` use invented inputs and
do not certify any real equipment.
