# Repeated IPv4 loopback receive-queue control

## Question and fixed plan

Can a successful UDP send coexist with missing receiver payloads even
when the offer schedule is demonstrated? Does an intentionally paused
receiver repeatedly expose a different failure boundary from the
[Unix datagram control](pilot-local-repeatability.md)?

Freeze ABBA and BAAB blocks before starting. A has no planned initial
read pause; B has 120 ms. Each of the eight executions uses a fresh
pair of connected IPv4 UDP sockets bound exclusively to 127.0.0.1,
200 offers per direction, 1448 useful bytes per offer, a 2 ms period,
and 1.5 ms tolerance. The requested send and receive buffers are
8192 bytes; Linux reports 16384 bytes for both, in both directions
of every run. These are socket settings, not measured datagram capacities.
All runs enable Linux SO_RXQ_OVFL and collect a separately identifiable
post-drain marker from each receiver. The [Linux socket manual](https://man7.org/linux/man-pages/man7/socket.7.html)
defines the ancillary value as a cumulative socket-specific drop count.
Absence of the ancillary value is not a measured zero.

The actual run used Linux 6.18.64 x86_64 and Python 3.12.16, from
repository revision 269e5c67c2b4f9c0671569bb1df0ae2d0e638a98.
Both directions and all eight executions, including incomplete timing
rosters, are preserved in the observed summary. No external IP, physical
link, instrument, or hardware is involved.

```sh
set -eu
export PYTHONPATH=src
scratch=$(mktemp -d)
printf '%s\n' 'A B B A B A A B' > "$scratch/order.txt"
uname -srm > "$scratch/platform.txt"
python --version >> "$scratch/platform.txt"
i=0
for arm in $(cat "$scratch/order.txt"); do
    i=$((i+1))
    pause=0
    if [ "$arm" = B ]; then pause=120000; fi
    d="$scratch/$i-$arm"
    python -m oma.pilot_local_independent "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us "$pause" --ipv4-loopback --rxq-overflow
    python -m oma.pilot_local_independent_replay "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us "$pause" --ipv4-loopback --rxq-overflow \
       > "$scratch/$i-$arm-replay.json"
done
```

## Actual observations, December 25, 2026 (IST)

Forward and reverse directions are distinct; below, each paired cell
is forward / reverse, not a rate or independent replication.

| Run | Arm | Read-loop delay (µs) | Send returns | Late skips | Exact payloads | Drop witness |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | A | 152 | 200 / 200 | 0 / 0 | 200 / 200 | absent / absent |
| 2 | B | 120223 | 199 / 198 | 1 / 2 | 145 / 144 | 54 / 54 |
| 3 | B | 120140 | 200 / 200 | 0 / 0 | 146 / 146 | 54 / 54 |
| 4 | A | 144 | 200 / 199 | 0 / 1 | 200 / 199 | absent / absent |
| 5 | B | 120150 | 199 / 199 | 1 / 1 | 145 / 145 | 54 / 54 |
| 6 | A | 193 | 200 / 200 | 0 / 0 | 199 / 199 | 1 / 1 |
| 7 | A | 209 | 200 / 200 | 0 / 0 | 200 / 200 | absent / absent |
| 8 | B | 120132 | 199 / 199 | 1 / 1 | 146 / 146 | 53 / 53 |

All eight closed acquisitions were independently replayed against the
fixed relative plan. There were zero would-block outcomes. For each
direction, planned = returned + skipped (here), and returned = retained
+ returned without an exact receipt. The resulting aggregates are:

| Arm / direction | Planned | Returned | Retained | Returned without exact receipt |
| --- | ---: | ---: | ---: | ---: |
| A forward | 800 | 800 | 799 | 1 |
| A reverse | 800 | 799 | 798 | 1 |
| B forward | 800 | 797 | 582 | 215 |
| B reverse | 800 | 796 | 581 | 215 |

A retained 1597/1600 planned duplex payloads (99.8125%) and B
1163/1600 (72.6875%), an observed difference of 27.125 percentage
points. Every present post-drain counter matches the cardinality of
returns without exact receipts on that socket; no identity of a
particular dropped packet is established by the counter itself.
Absent counters occur only when all returns have exact receipts here.
Do not impute a counter value. Runs 1, 3, 6 and 7 demonstrate the
full timing schedule in both directions; the other runs remain part
of the fixed roster. The recorded schedule predicate checks send
call bounds as well as skipped opportunities.

Run 6 is particularly important: with no planned pause, all 400
duplex offers return successfully, yet one actual drop witness
appears on each socket, and only 398 payloads are retained.
No pause is not a guarantee of uninterrupted reader execution or
of complete service. The cause of that particular delay is not
established. Run 3 independently shows the effect more strongly
with the planned pause and complete offer timing.

The earlier Unix control had explicit local send refusals during
the pause, whereas this IPv4 control had none, with missing payloads
instead. This is a descriptive distinction between the observed
socket configurations, not a causal comparison of transport
implementations, capacity estimate or general Linux guarantee.
It demonstrates why a field experiment must separately retain
scheduled opportunities, send results, receiver payload evidence,
and local drop diagnostics. A successful send or complete schedule
does not qualify delivery; socket drops must not be relabeled as
copper, fiber, Ethernet or physical bit errors.

The [observed summary CSV](pilot-ipv4-rxq-repeatability-observed.csv)
contains each direction, timing flag, buffer values and SHA-256 of each
acquisition report and independent replay output. The underlying
unaltered acquisition/replay directories have been retained separately
as a compressed evidence archive, SHA-256
`c72ef0c624f01fe8f2aa6dc5c68b33dca06773f9859b55fb6cceed3fc466e552`.
The CSV is a summary, not the raw evidence or proof of authenticity.
A new run need not reproduce the exact timing, drops or hashes.

These are observations from one software environment, not a statistical
confidence interval or evidence of optical energy savings. Capture
completeness and service qualification remain false for all runs.
The frozen 32 Gb/s matched-link model is unaffected; physical validation,
actual two-switch power acquisition and independent repeatability
remain pending.

## Interior separation between retained reads

A no-planned-pause flag does not describe the entire reader history.
The optional replay flag `--read-gap` merges the closed read-call
timestamp envelopes from both retained receipt files. It reports
the largest strictly positive interior separation between these
envelopes (earliest in a tie), or null when no such separation is
witnessed. Overlapping and touching envelopes are merged;
neither file order nor packet sequence is used to infer interleaving.
Every successful send-call envelope strictly inside the selected
gap is counted by direction, distinguishing offers with and
without an exact retained receipt. Send calls that meet or cross
a gap boundary are excluded, not silently allocated.

For the retained December 25 archives, add `--read-gap` to the
independent replay commands above. All original output fields
remain identical; the flag adds only the following diagnostic.

| Run | Largest interior separation (µs) | Enclosed returned calls F / R | Of these, without exact receipt F / R |
| ---: | ---: | ---: | ---: |
| 1 | 3584 | 1 / 1 | 0 / 0 |
| 2 | 5936 | 2 / 1 | 0 / 0 |
| 3 | 2998 | 1 / 1 | 0 / 0 |
| 4 | 3368 | 1 / 0 | 0 / 0 |
| 5 | 4099 | 1 / 1 | 0 / 0 |
| 6 | 16179 | 8 / 8 | 1 / 1 |
| 7 | 2450 | 1 / 1 | 0 / 0 |
| 8 | 3886 | 1 / 1 | 0 / 0 |

In run 6, the reverse read for sequence 90 ends no later than
295856526 µs, and the forward read for sequence 91 begins no
earlier than 295872705 µs on the same recorded monotonic clock.
The two CSVs thus have an interior separation of 16.179 ms.
The independent sender ledgers place all eight returns (91-98)
in each direction strictly between the envelopes. Exactly
seven of these were retained per direction; sequence 98
was absent in each receiver export. The post-drain markers
independently reported a socket-local count of one each.

This does not identify the cause of the read separation (empty
polls and scheduling are not recorded), the physical location
of a drop, actual queue occupancy, or a maximum safe gap.
It is an observed separation in retained receive-call evidence,
not a continuous witness that the reader was idle. The metric
intentionally excludes both edges of the capture, including B's
initial planned pause, and says nothing about unrecorded reads.
A missing row in an incomplete export can also widen a gap.
The original scope and false qualification flags remain unchanged.

Unit tests independently check merged overlapping intervals,
boundary-touch exclusion for send envelopes, the earliest
tie rule, and a fresh bounded local replay against a
per-microsecond occupancy oracle. No new run is required to
analyze the original eight captures.

The [separate collector phase control](pilot-collector-phases.md)
adds optional wall-time and thread CPU evidence; it does not reconstruct
the uninstrumented historical gap.

The [separate same-socket observation-time control](pilot-meminfo-timing.md)
compares the live SO_MEMINFO count with queued and post-drain SO_RXQ_OVFL
ancillary values; it neither replaces the marker nor revises these runs.
