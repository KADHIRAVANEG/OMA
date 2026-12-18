# Read network counter changes as scoped evidence

A receiver record counts this test's delivered payload. A namespace,
interface, or socket counter counts events in its **own** scope. Keep the
counter diagnostic beside the [sender/receiver evidence](pilot-receiver-evidence.md).
Do not add overlapping counters, subtract them from missing payload, or
use a clean counter as a link pass, a bit-error-rate bound, or proof that
no packet from the test was lost.

## Record what could break continuity

- Record the run, receiver host, source and specific namespace, port or
  socket instance on every read. A familiar device name is not enough
  after a restart or device reset. Supply independent epoch evidence or
  record it as unknown. Host boot ID alone does not witness a port reset.
  The IF-MIB defines a [counter discontinuity marker](https://www.rfc-editor.org/rfc/rfc2863.html)
  for counters in that MIB; do not apply it to other counters by analogy.
- Specify width when the counter wraps, or the evidence that the chosen
  representation will not wrap during this observation. No numerical
  change is not evidence that a modular counter did not wrap. Supply a
  justified **upper bound on all increments between reads** when resolving
  a modular delta, including possible overhang and unrelated events in
  scope. The offered rate of one stream does not supply that bound.
- Retain read-time bounds on the window's clock. Both reads must be
  reliably ordered. A positive delta across a window and its surroundings
  is not proof the change happened inside. With a valid zero across a
  surrounding interval, the named counter did not increase during the
  trial, under the stated continuity assumptions. A shorter interval
  offers no upper bound for the whole trial.
- On Linux, the process's [network namespace scopes /proc/net](https://man7.org/linux/man-pages/man5/proc_pid_net.5.html).
  IPv4 UDP receive-buffer errors are a diagnostic for that captured scope,
  not attribution to the test stream. For interface or driver-specific
  counters, check the [Linux device statistics definitions](https://docs.kernel.org/networking/statistics.html)
  and the actual driver. Comparing counts across different semantics
  can be misleading even when the field labels look similar.
- Keep raw snapshots, the reference used for the epoch and clock, and the
  analysis input. The report hashes its exact input bytes. This binds
  the report to those bytes, not to the hardware or truth of the supplied
  declaration.

## Replay a checked synthetic example

```sh
PYTHONPATH=src python -m oma.pilot_counter_io replay \
  docs/research/fixtures/pilot-counter-wrap-synthetic.json
```

The invented counter changes from 250 to 3. With its 8-bit width and a
known maximum of 9 events, only 9 fits. Because the reads surround the
trial with timing overhang, only 0–9 events are supported **inside** it.
Changing the bound to 265 admits both 9 and 265. The report should then
withhold a numeric delta. A changed epoch invalidates either comparison.

To inspect just the named field in an independently saved snapshot:

```sh
PYTHONPATH=src python -m oma.pilot_counter_io extract-snmp path/to/retained-snmp.txt
```

The second command does not infer chip/register width, clock, continuity,
or link health. Missing values are reported as null, not zero.
