# Independent local offers and a paused collector

The synthetic stall control predicted that a fixed offered schedule and a
completion-driven workload can differ. The earlier duplex spool waited for
each pair of receipts before offering the next pair. This bounded Linux
rehearsal instead gives a single sender thread a frozen duplex offer plan
and a separate collector thread its own start time. The sender does not
wait for the collector or retry refused sends. It uses only an anonymous
Unix datagram socket pair, with no IP route, Ethernet or optical hardware.

## Reproduce

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
for pause in 0 120000; do
  python -m oma.pilot_local_independent "$scratch/$pause" \
    --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
    --pause-us "$pause"
done
```

The 400 ms half-open offer plan contains 200 ticks per direction.
Payloads are prepared before the timed loop. The two directions are offered
sequentially at each tick; parallel sender timing is not claimed. Each
direction has a full roster of decisions: a nonblocking send returned the
entire frame, a nonblocking send refused with would-block, or a late
decision skipped the send entirely. No catch-up is attempted. A skipped
row retains the decision time and no after-call timestamp. Attempt
bounds bracket the actual application call, not wire departure. The
collector pauses before its first read for the specified interval, then
spools observations to the raw writer and drains after the last decision.
The observed first read-loop time is retained separately from its planned
start. The requested send buffer is 8192 bytes; the reported socket
option value is not a queue size in datagrams. Linux scheduling,
allocation, and file writing affect the observed outcomes.

## Observed software execution, December 24, 2026

Each arm ran once, sequentially, with identical offer plans relative to
their separate monotonic start times. The first collector loop started
1051 microseconds after the no-pause plan start and 120142 microseconds
after the planned 120 ms pause arm's start.

| Arm | Direction | Planned | On-time attempted | Skipped late | Would-block | Returned / exact retained unique | Exact retained useful bits |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No planned pause | Forward | 200 | 199 | 1 | 0 | 199 / 199 | 2,305,216 |
| No planned pause | Reverse | 200 | 199 | 1 | 0 | 199 / 199 | 2,305,216 |
| 120 ms planned initial pause | Forward | 200 | 200 | 0 | 53 | 147 / 147 | 1,702,848 |
| 120 ms planned initial pause | Reverse | 200 | 200 | 0 | 53 | 147 / 147 | 1,702,848 |

For both arms, independently reopened all closed files and checked sizes
and SHA-256 against the reports. Reconstructed the attempt schedule audit
from the full decision roster and verified exact retained sequence IDs and
payloads against successful send returns. The no-pause arm did not meet
its planned timing roster. The paused arm met all attempt timing bounds
but 26.5% of its offers were refused locally in each direction; these
offers were not successfully queued. This is a concrete example of why
an attempted-load schedule cannot substitute for delivery evidence.
It is not a repeatability claim, a Linux queue-capacity measurement,
an optical/copper comparison, a physical loss estimate, or a rated
service qualification.

Reports explicitly mark capture completeness and service qualification
false. Absence of receipt is not assigned to link loss. The writer
report describes retained records, not continuous capture coverage or
durable storage. A read or write error does not produce a completed
report. A different run may have different misses and refusals;
tests must not assert particular numerical outcomes. The first physical
pilot still requires matched equipment, independently established
coverage, service windows and synchronized power measurements.

See the [repeated local control and independent file replay](pilot-local-repeatability.md) for a subsequent predeclared eight-run experiment.
