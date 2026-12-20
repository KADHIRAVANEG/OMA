# Local suspend evidence for Linux traffic hosts

This optional shakedown diagnostic answers one question: could host suspend
invalidate a meter window that looks normal in the traffic host's elapsed time?
It does not synchronize two hosts, authenticate a session, verify uninterrupted
packet service, or change a watt or useful-bit denominator.

## Collection contract

1. Before the trial, declare the Linux traffic-host roster, named local capture
   IDs and the largest allowed suspend time. Freeze the bound before looking
   at an energy contrast. Record host, boot, time namespace and capture IDs
   with actual readings, not reconstructed from the expected roster.
2. In each unchanged session, surround each `CLOCK_BOOTTIME` read with two
   `CLOCK_MONOTONIC` reads in that order. Retain integer nanoseconds, clock API
   identity and read ordering. Establish the accepted service start and stop
   in that same host/session clock separately from meter time. If an edge
   has uncertainty, the replay's exact-edge form is not appropriate unless
   the pair's scope is witnessed over the full edge uncertainty.
3. A covering pair, strictly outside both service edges, supports an upper
   bound. A contained pair, strictly inside both edges, supports a lower
   bound. Do not assume simultaneous events from equal MONOTONIC timestamps:
   that clock can keep the same value across suspend. Data only before/after
   the trial can show possible suspend, not that it was in service. Missing
   pairs or hosts are unknown unless other admissible bounds decide the case.
   Treat contradiction as invalid evidence, preserve raw rows, and rerun
   if necessary. A suspend inhibitor is not a continuity measurement.
4. Maintain receiver delivery, settling, meter-window and clock-alignment
   checks independently. Neither a supported absence bound nor an unknown
   result is permission to fill in missing service or claim an energy rank.

For a BOOTTIME read B between MONOTONIC reads M0 and M1, its local offset lies
in [B−M1, B−M0]. Subtract the start interval from the stop interval with crossed
endpoints; intersect with nonnegative growth because BOOTTIME, unlike
MONOTONIC, counts suspend. A fixed offset cancels only across an unchanged
session. Sources: [Linux clock documentation](https://man7.org/linux/man-pages/man2/clock_gettime.2.html)
and [Linux time namespaces](https://man7.org/linux/man-pages/man7/time_namespaces.7.html).

## Reproduce an invented counterexample

```sh
PYTHONPATH=src python -m oma.pilot_linux_clock_io docs/research/pilot-linux-suspend-synthetic.json
```

The four invented read brackets constrain in-service excess to
19.99992–20.00008 seconds, exceeding the specified 10 ms allowance. With only
the outer pair retained, the lower bound becomes zero and the result unknown.
A separate arithmetic illustration: 600 seconds at 7.9 W plus 20 seconds of
sleep at 6 W yields 4,860 J. Host-only division by 600 seconds gives 8.10 W,
which would reverse an apparent comparison with an 8 W reference. Dividing
by 620 seconds instead gives about 7.84 W, still a mixed-service result and
not a valid matched trial. No laptop, meter or physical link was tested.
