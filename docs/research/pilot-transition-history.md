# Audit physical transition history before comparing pilot power

The timing rule in [pilot timing](pilot-timing.md) can balance shared time
drift even when the physical states that preceded each window differ.
Do not infer the previous physical medium from the previous accepted row.
A rejected run can still change the link or trigger a reset.

Record activity on the same clock as the accepted-window CSV. Keep a separate
operator event CSV with header `event_id,start_us,end_us,after`. Log the
actual switch, same-medium reset, or gap in known state, not just the planned
sequence. Use `copper`, `fiber` or `unknown` for the state after the event.
Retain failed/rejected attempt identifiers in the notebook, and link their
physical events to the event IDs. Do not log traffic starts as physical resets
unless they actually disturb the link. Overlap with a window is reported as a
disruption. Reported time since an event is measured from its **end**.

Record the continuously observed span, initial state, independent settling
minimum for each medium and any uncertainty in the clock. If coverage is
unknown, mark it unknown. A declared span checks the input boundaries, not
whether all real events were captured. An unchanged row can still carry a
transient from an earlier event. An initial medium alone does not establish
how long it had settled.

## Replay a synthetic rejected-attempt witness

```sh
PYTHONPATH=src python -m oma.pilot_history_io \
  docs/research/fixtures/pilot-history-windows-synthetic.csv \
  docs/research/fixtures/pilot-history-events-synthetic.csv --initial copper \
  --observed-start-us -60000000 --observed-end-us 4260000000
```

Both media have equal first and second time moments. With initially settled
copper and no rejected attempt, there are three next accepted windows after
a switch for fiber and two for copper. An illustrative +160 mW contribution
only to each of those windows adds +40 mW to the difference of the two means.
The logged rejected copper attempt and return to fiber make those counts four
and two, adding +80 mW instead without changing the accepted window times.

That arithmetic is a synthetic witness, not measured bias, a settling
recommendation, or a correction. Neither equal counts nor a passed minimum
proves the absence of carryover. Retain all observations and decide before
data collection how incomplete or disturbed blocks will be handled.
