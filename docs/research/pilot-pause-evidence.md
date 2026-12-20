# Optional Gigabit pilot PAUSE diagnostics

Ethernet link-layer PAUSE counters count MAC control frames at a named
physical port. They do not identify the affected application stream.
Capture the model and firmware, port and peer, administrative setting,
reported operational flow control, original Rx/Tx outputs, timestamp bounds,
and counter-reset history. Keep both uplink ends and the relevant access
ports in the diagnostic roster when those ports are available. A missing
driver statistic is not an observed zero. The
[Cisco Catalyst 1200 guide](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/cli/C1200-cli/ethernet-configuration-commands.html)
documents separate Received and Transmitted Pause Frames fields under
the interface counters. Verify the actual model and firmware before use.

A fresh monotone prefix observation is defined as counting increments strictly
before its true acquisition time. Do not assume a management read provides
that semantics, an aligned clock, or continuity; check for caching, reboot,
clear, wrap and reinitialization. The offline tool requires an explicit
same-counter witness covering all snapshots. Clearly internal reads give a
lower bound; enclosing reads give an upper bound. One positive enclosing
delta does not locate the increment inside the test. An enclosing zero means
no increments during the declared window under the counter assumptions, not
that there was no PAUSE state at its start or no other queueing. Do not add a
peer Tx view and a local Rx view to obtain a total number of events.

```sh
PYTHONPATH=src python -m oma.pilot_pause_io docs/research/fixtures/pilot-pause-synthetic.json
```

In this invented pair the Tx bracket establishes one in-window increment;
the peer Rx evidence only limits the count to 0–1. Neither gives a duration.
The [UNH-IOL Clause 31B test suite](https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL31_FC/flow_control_testsuite_v1.6.pdf#page=8)
explains the 512-bit-time quantum, a zero operand and replacement by later
requests. At 1 Gb/s, an operand of 65,535 represents 33.55392 ms nominally.
Under a separate idealized one-second example, 800 Mb of useful delivery
could still be achieved with that amount of unavailable time if the rest
sustained about 827.775 Mb/s. The example assumes headroom and is not a
switch prediction or timer measurement. Leave counters diagnostic: they do
not establish congestion, physical BER, packet loss, EEE residency or an
energy benefit. No device was configured or measured to create this example.
