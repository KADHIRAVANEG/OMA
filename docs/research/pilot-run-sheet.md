# Draft a counterbalanced Gigabit bench run sheet

Use this after verifying the proposed equipment, switch boundary and same-medium
shakedown conditions, but before collecting a copper/fiber comparison. It is
an offline planning tool. It does not touch switches, configure traffic, start
a timer, qualify service, or produce accepted measurement windows.

1. Decide the useful comparison window from meter resolution, actual
   instrument behavior, and traffic evidence. Use the [display resolution
   planning screen](pilot-meter-display-export.md) as a separate check, not as
   proof that a given duration is sufficient.
2. Record expected time for each direction of the physical swap and resettling,
   plus the gap between two windows running with the same configuration.
   Use the larger swap budget on both sides. The shorter leg waits without
   the comparison workload until the scheduled window, and the between-block
   gap must also fit a swap. Include time for setup in the schedule and reserve
   extra time separately for raw export, cleanup or an unplanned delay.
3. Freeze a full eight-run ABBA/BAAB block, the actual test scope and the rule for
   recording rejected or failed slots. The planner refuses an over-budget
   roster rather than silently dropping a final slot. It creates only
   offsets from a future session anchor. Record actual common-clock windows
   and capture IDs separately, with a distinct identity for any authorized
   repeat. Do not copy plan offsets into a measured timing input or replace
   a rejected run by overwriting its row.
4. Before acquisition, [budget the retained receiver and meter exports](pilot-capture-storage.md).
   A roster can fit the time limit and still exceed available capture storage.
5. Use [timing and drift checks](pilot-timing.md) on the accepted measured
   epochs. The run sheet's planned first moments are zero, and the two
   planned second-moment terms are opposite in the identical mirrored design.
   This geometry does not establish actual settling, equal timing,
   or a shared quadratic drift law across real half-blocks.

The following **invented timing example** fits in an eight-minute budget,
using a 30-second test window purely for demonstration:

```sh
PYTHONPATH=src python -m oma.pilot_run_sheet_io synthetic-session \
  --pairs 1 --first copper --window-s 30 --setup-s 45 \
  --copper-to-fiber-s 15 --fiber-to-copper-s 25 --same-medium-gap-s 10 \
  --between-blocks-s 30 --session-limit-s 480 --format csv
```

It yields eight planned rows in 435 seconds, leaving 45 seconds unallocated.
A 434-second budget emits no rows. Use JSON instead of CSV to see planned
moments; the CSV has blank actual fields for an operator to complete only at
the bench. Treat 30 seconds and the swap times as invented; none of the sample
values comes from a switch, an actual booking, or an instrument run.
