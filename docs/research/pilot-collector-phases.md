# Separate local collector phases from retained receipt gaps

The [earlier local IPv4 control](pilot-ipv4-rxq-repeatability.md)
observed a 16.179 ms retained-read separation with two missing
payloads despite all 400 send calls returning successfully.
It did not record the activity inside that separation.
The single collector calls the receipt writer synchronously
after each successful read, before trying the next socket.
That writer hex-encodes data, serializes CSV and writes to a
text stream. Empty polls and requested sleeps are not included
in raw payload receipt rows. The writer's final flush occurs
after drain, not inside the historical gap.

It is unsafe to attribute the old separation to a slow writer
or to a physical medium. To inform whether writer decoupling
or polling investigation is useful, the optional
`--phase-trace` flag records four phases: the successful and
empty receive-call wrappers, the synchronous record call,
and the requested empty-pass sleep. It brackets these using
monotonic nanosecond samples, with a separate thread CPU
delta inside the record-call wall envelope. See
[Python time](https://docs.python.org/3.12/library/time.html#time.thread_time_ns)
and the [Linux thread CPU clock](https://man7.org/linux/man-pages/man2/clock_gettime.2.html).
Elapsed time inside a call does not prove disk I/O, a lock
wait, CPU use, or scheduler inactivity. A thread CPU delta
measures execution time, not time runnable.

The collector stores bounded phase events in a preallocated
65,536-slot list. It does not write the diagnostic file while
collecting. The separate CSV and manifest are exported only
after the collector joins; any discarded events mark the
phase trace incomplete. This status refers to this diagnostic
only, not completeness of receiver coverage or service.
Uninstrumented acquisitions and the independent receipt
replay continue to use the original report contract. The
trace itself adds clock reads and Python bookkeeping;
it must not be assumed nonperturbing.

## Phase discrimination, not reconstruction

Three invented histories share the same 16 ms gap between
retained read envelopes and eight enclosed successful offers.
One writer call can span 15.999 ms with only 40 µs of thread
CPU; another history has a 20 µs writer and ten observed
empty polls; a third writer spans 15.999 ms with 15.750 ms
of CPU. Those are distinct phase histories, not measurements
or estimates of the earlier run. The test controls verify
that the analyzer distinguishes the observed brackets without
inventing a cause. Intersect serial phase envelopes with the
recorded gap; uncovered remainder is unallocated, not idle.
Do not prorate the CPU delta of a clipped record call.
Incomplete phase traces cannot qualify a phase breakdown.

## Actual matched diagnostic on/off runs, Dec 25, 2026 (IST)

Before execution the order was fixed as ABBA BAAB, where A is
trace disabled and B trace enabled. Every execution uses fresh
IPv4 loopback sockets and the same 200 scheduled 1448-byte
offers per direction, 2 ms period, 1.5 ms tolerance, no initial
pause, and the socket drop counter enabled. Linux 6.18.64
x86_64, Python 3.12.16. This separate control uses the
instrumented acquisition implementation from this revision;
the original eight captures are unchanged.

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
    d="$scratch/$i-$arm"
    if [ "$arm" = B ]; then set -- --phase-trace; else set --; fi
    python -m oma.pilot_local_independent "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us 0 --ipv4-loopback --rxq-overflow "$@"
    python -m oma.pilot_local_independent_replay "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us 0 --ipv4-loopback --rxq-overflow --read-gap \
       > "$scratch/$i-$arm-replay.json"
done
```

All runs are retained, not merely those satisfying timing.
No would-block returns occurred. All successful returns had
an exact receipt, and the marker ancillary counter was absent
in each direction (not a measured zero). No run demonstrated
the full timing schedule in both directions.

| Run | Arm | Returned / retained F / R | Late skips F / R | Largest interior gap (µs) | Matching writer trace rows |
| ---: | :---: | ---: | ---: | ---: | ---: |
| 1 | A | 191 / 191 | 9 / 9 | 5362 | unavailable |
| 2 | B | 200 / 200 | 0 / 0 | 2857 | 400 |
| 3 | B | 199 / 196 | 1 / 4 | 4236 | 395 |
| 4 | A | 198 / 197 | 2 / 3 | 6999 | unavailable |
| 5 | B | 189 / 189 | 11 / 11 | 10734 | 378 |
| 6 | A | 199 / 199 | 1 / 1 | 4000 | unavailable |
| 7 | A | 193 / 192 | 7 / 8 | 10028 | unavailable |
| 8 | B | 198 / 197 | 2 / 3 | 5729 | 395 |

A retained 1560/1600 planned payloads, B 1568/1600, a
descriptive difference of 0.5 percentage points. Both have
schedule misses and considerable timing variation. This sample
does not establish an instrumentation overhead bound or a
benefit of tracing. The historical unretained-payload case
did not recur.

The following exact wall-time intersections are in ns.
The read and empty brackets wrap the read helper, not
just the kernel system call. Unallocated portions include
untraced work or sampling/recordkeeping gaps.

| Run | Read | Empty | Record | Sleep | Unallocated |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 21802 | 58058 | 57848 | 2681520 | 37772 |
| 3 | 22778 | 1119403 | 62066 | 2783912 | 247841 |
| 5 | 8956832 | 136644 | 56185 | 1518717 | 65622 |
| 8 | 31315 | 169907 | 55294 | 5402604 | 69880 |

Run 5 has the largest interior separation among these runs:
10.734 ms, of which 8.956832 ms intersect the successful
read wrappers and only 0.056185 ms the writer call. One
forward read wrapper crosses the gap edge; the actual
receive timestamp bounds are narrower than the outer wrapper.
This distinguishes a call phase, not its internal cause.
The largest record call across run 5 was 1.973192 ms wall
and 1.970575 ms thread CPU, elsewhere in the capture.
It is not valid to attribute that record maximum to the
largest read gap. These observations do not justify replacing
the writer on the assumption it caused the historical losses.

The [observed CSV](pilot-collector-phase-observed.csv)
preserves per-direction offers, gap, trace-cap and clock
summary with raw manifest and replay file hashes. The shared
trace statistics are repeated on both direction rows; do not
sum them twice. The complete raw trace/offer/receipt archive
was retained separately, SHA-256
`e5d58b80fecbece5c89d1bd662ae3c62eb73122d885a49c5a49e25d4a89c65b3`.
These files can be replayed with the commands above, and
`oma.pilot_collector_phases.summarize_interval` uses exact
integer overlaps after loading the trace's Event rows and
verifying its manifest. The CSV is a summary, not raw
evidence or proof of authenticity.

No physical trial, throughput qualification, wire loss,
energy savings or causal explanation of the earlier run
follows. Capture/service qualification remains false.

## Independent phase-sidecar reconciliation

The optional phase diagnostic now has an independent replay
entry point. Keep the original payload replay separate:
add `--phase-trace` only when the acquisition recorded
a sidecar, optionally alongside `--read-gap`, for example

```sh
python -m oma.pilot_local_independent_replay "$scratch/5-B" \
   --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
   --pause-us 0 --ipv4-loopback --rxq-overflow --read-gap --phase-trace
```

Before computing any phase partition, replay verifies the
bounded sidecar bytes against the strict, unambiguous
manifest and exact integer fields. It requires serial
brackets within the collector interval, the actual alternating
poll order, a matching record phase after each successful
read, sleep only after a full empty pass, and a final empty
drain pass in a complete trace. It reconciles the successive
successful read wrappers to the separately verified raw
receipt envelopes for the same direction, allowing the
integer-microsecond rounding interval. A capped trace may
end at any point and is reconciled only as a prefix; its
phase partition is null even if payload replay succeeds.

All four actual trace-on files (runs 2, 3, 5, 8) independently
reconcile to their original raw exports and reproduce the
phase table above exactly. Removing the optional diagnostic
from the replay object leaves every original field unchanged.

An actual adversarial scratch copy of run 5 retained its
original payload and offer files. The first forward read's
outer bracket was originally [212177503313, 212177887228] ns.
Changing only its lower endpoint to 212177887228 makes a
valid nondecreasing, zero-duration phase envelope. Recomputing
the phase CSV size and digest leaves counts and ordering
intact, but the altered wrapper cannot contain the raw
receipt's rounded read-start sample. Independent phase
replay refuses it; ordinary payload replay remains usable
and continues to withhold service. This is a consistency
test, not tamper authentication or evidence of actual
corruption in the retained original. Even complete diagnostic
files cannot prove every unrecorded interval was idle.

The tests also exercise duplicate JSON fields, a wrongly
paired record phase, and a capped prefix that does not
produce an interval partition.
