# Bind accepted capture windows to the intended pilot block

The fixed block roster gives the comparison denominator. A capture label
alone does not establish that the data came from its assigned time slot.
Before the run, record the two role-labelled slots, their common clock epoch,
and any minimum inter-leg separation. Preserve the configured order; do not
sort the actual captures to make a reversed pair look valid. Separately record
the uncertainty of each endpoint on that clock. A host file-write timestamp
does not, by itself, identify an acquisition endpoint.

Containment is guaranteed only when the earliest admissible start and latest
admissible end lie inside the planned half-open interval. An end exactly at the
right boundary qualifies. The separation interval is earliest second start
minus latest first end through latest second start minus earliest first end.
A lower bound at the minimum qualifies; an upper bound below it rejects;
anything straddling the threshold is unresolved. Missing witnesses remain
unresolved. The rectangular bounds are conservative if clock or endpoint
errors are correlated. The screens do not infer a joint feasible realization
from individually unresolved checks.

```sh
PYTHONPATH=src python -m oma.pilot_leg_window_io docs/research/fixtures/pilot-leg-window-synthetic.json
```

In the invented fixture, midpoint end/start values give a 2.2 ms gap and
would clear the 2.0 ms requirement. The actual evidence permits 1.8–2.6 ms,
with possible slot overrun as well. Keep the block in the planned denominator
and withhold timing qualification instead of selecting a favorable timestamp.
A time gap is not evidence that the switch actually settled. This diagnostic
does not authenticate clocks, detect a physical transition, establish matched
application service, or estimate power. No hardware was tested.

For a joined analysis that requires both service and witnessed slots before
using any power contrast, use the [timing-gated roster replay](pilot-timed-roster.md).
