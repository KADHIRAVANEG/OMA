# Repeated local independent-offer rehearsal

The first independent-offer experiment establishes a possible failure
mode, not repeatability. This second local control asks whether the
observed application-refusal difference persists when the same bounded
arms are repeated in both orders, while preserving late skips and exact
receipts instead of selecting only runs with a complete timing schedule.

## Plan and execution

Before execution the order was fixed to two four-run blocks, ABBA and
BAAB. A is the no-planned-pause collector; B is the 120 ms planned initial
pause. Both use 200 planned offers per direction with 1448 useful octets,
2 ms period and 1.5 ms tolerance. Each run uses a new anonymous connected
Unix datagram socket pair in a separate Python process. The same sender
thread offers both directions sequentially. The collector runs
independently and drains after the sender stops. No retries, catch-up,
external IP, hardware or meter.

```sh
set -eu
export PYTHONPATH=src
scratch=$(mktemp -d)
printf '%s\n' 'A B B A B A A B' > "$scratch/order.txt"
i=0
for arm in $(cat "$scratch/order.txt"); do
    i=$((i+1))
    pause=0
    if [ "$arm" = B ]; then pause=120000; fi
    d="$scratch/$i-$arm"
    python -m oma.pilot_local_independent "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us "$pause"
    python -m oma.pilot_local_independent_replay "$d" \
       --count 200 --size 1448 --period-us 2000 --tolerance-us 1500 \
       --pause-us "$pause" > "$scratch/$i-$arm-replay.json"
done
```

The second command reopens the closed evidence files, bounds their sizes,
checks hashes on the same bytes that are parsed, and checks every
decision against the separately supplied relative plan. A late skip
must not be counted as an attempted send. A would-block result has no
accepted bytes. Receipt IDs must match the successful returns exactly,
without duplicates, including intended payload, stream and byte length.
The writer record and schedule audit must agree with the independent
replay. A manifest hash is a consistency check, not an authenticity
signature; it cannot establish coverage or source provenance by itself.
The tool does not accept external captures as proof; it is limited to
this local rehearsal and explicitly withholds service qualification.

## Actual results, December 24, 2026 (IST)

All eight predeclared executions were retained and replayed. In this
particular experiment the forward/reverse counts were identical; the
table reports counts **per direction**, not aggregate duplex.

| Run | Arm | Initial read-loop delay (µs) | On-time attempts | Late skips | Would-block | Exact retained |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | A | 210 | 200 | 0 | 0 | 200 |
| 2 | B | 120120 | 200 | 0 | 53 | 147 |
| 3 | B | 120173 | 200 | 0 | 53 | 147 |
| 4 | A | 125 | 200 | 0 | 0 | 200 |
| 5 | B | 120147 | 199 | 1 | 53 | 146 |
| 6 | A | 822 | 199 | 1 | 0 | 199 |
| 7 | A | 842 | 200 | 0 | 0 | 200 |
| 8 | B | 120132 | 197 | 3 | 52 | 145 |

The [observed summary CSV](pilot-local-repeatability-observed.csv)
contains both directions and each acquisition report digest. The
summary is not the raw trace; retain the generated capture directories
to independently replay a specific run. New executions are not expected
to have byte-identical timestamps, hashes or numerical outcomes.

In A, 799/800 planned payloads (99.875%) per direction were retained
exactly, zero send refusals and one late skip. In B, 585/800 (73.125%)
were retained exactly, 211 refusals and four late skips. The observed
difference is 26.75 percentage points, with A retaining 199–200 and B
145–147 per direction. The two adjacent contrasts per block (AB, BA;
BA, AB) were 53, 53, 53 and 55 more exact receipts in A. Three of eight
runs did not demonstrate the complete timing roster: runs 5, 6 and 8
miss planned attempts; runs 1, 2, 3, 4
and 7 satisfy it. Retain all runs rather than filtering to those five.
The paused arm demonstrates that even a complete attempted schedule can
contain explicit local refusals.

This is descriptive evidence from a small repeated software control,
not a statistical confidence interval, independent-host replication,
link loss, physical board validation, or evidence of a copper/optical
energy difference. The alternating order helps avoid a single
directional order bias; it does not establish independence or remove
scheduler, platform and resource effects. No queue capacity is inferred.
It supports the methodological requirement to preserve planned offers,
actual attempted sends, admission and useful delivery separately.

## Serial sender chronology in replay

The current acquiring sender is one loop: for each sequence it
makes the forward decision (and completes any send call), then
the reverse decision, then advances to the next sequence.
The collector can report its final drained pass only after
the sender signals completion. Per-direction counts, a matching
schedule audit and a recomputed file digest were previously
insufficient to establish even this internal consistency.
A local regression retained a real eight-offer IPv4 rehearsal
and changed the final reverse send-return timestamp to one
second beyond the reported collector end, recomputing the
digest and schedule audit. The earlier replay reconciled those
impossible timestamps. It did not claim physical service.

Replay now reconciles both decision ledgers in actual sender
order, including skipped opportunities. A previous return
ceiling more than one microsecond above the next decision
floor is incompatible with the recorded serial sender.
One microsecond of overlap is allowed for floor/ceil conversion;
these are not exact timestamps. Every decision and reported
return must also be no later than the collector end.
This rejects contradictory evidence, not all uncertain
ordering, and is specific to this single-sender acquisition
implementation. Do not apply it to distinct concurrent senders.

The same narrow chronology requirement applies to successive
rows of each actual collector output: the file is written
in read-call order. A second regression swapped the first and
last raw receipt rows of a valid 40-offer local file and
recomputed its manifest. The prior replay accepted the retained
count despite decreasing read timestamps. It now rejects
impossible per-direction collector chronology, without
imposing sequence-number order on received datagrams or
guessing how the two separate files interleaved.

Three bounded software-only sanity runs (40 scheduled offers
per direction, 1448 useful bytes, 4 ms period, 3.5 ms tolerance)
replayed successfully under the stricter check: Unix and IPv4
loopback with no intentional pause each returned and retained
40 per direction; the Linux IPv4 queue probe with 160 ms
initial receiver pause returned 40 but retained seven per
direction. These are local observations in one environment,
not promised scheduler behavior, Ethernet delivery, or physical
power/BER evidence. Capture/service qualification remains false.

The regression and the independent rounding-bound controls
are reproduced by the existing replay test entry point:

```sh
pytest -q tests/test_pilot_local_independent_replay.py tests/test_target_b_rxq.py
```

## Unambiguous manifest decoding

A digest proves consistency with the bytes it covers, not that
the manifest has one interpretation. An independent local
regression inserted conflicting duplicate `service_qualified`
fields (one true, one false) into an otherwise valid report.
The previous decoder silently kept the last value and replay
accepted the report. Another regression substituted a JSON
boolean for the zero pause/count and a floating-point number
for an integer stream identifier. Ordinary Python equality
still accepted those substitutions.

Replay uses the existing bounded strict JSON decoder, rejects
duplicate fields at every nesting level and nonfinite numbers,
and requires exact report, plan and per-direction field sets.
It compares independently recomputed counters, flags, schedules,
file records and stream identifiers by exact JSON type as well
as value. Socket buffer sizes must be positive integers.
The format remains the original local-rehearsal report; no
change to acquisition or the independently declared plan is
required. A valid JSON file with a recomputed digest is still
not authenticated evidence. This is a schema/consistency
control, not an assurance of complete capture, physical
delivery or measurement accuracy.

```sh
pytest -q tests/test_pilot_local_independent_replay.py tests/test_target_b_rxq.py
```

A separate [repeated IPv4 loopback receive-queue control](pilot-ipv4-rxq-repeatability.md)
uses the same planned workload to retain receiver-local drop witnesses
without treating successful sends as delivered data.

### Cross-direction collector chronology

The two retained raw files come from one serial collector,
not independent reader threads. Direction-local chronology
alone does not establish that their rounded envelopes are
jointly possible.

In retained IPv4 repeatability run 1-A (200 offers each,
1448 useful octets, 2000 us period, 1500 us tolerance, no
planned pause), the first forward read was recorded as
[291871608,291871644] us and the first reverse read as
[291872182,291872186] us. In a disposable copy, replacing
the forward bracket with the reverse bracket and recomputing
the raw file manifest preserved both local file orders and
all 400 exact payload checks. The previous default replay
accepted this copy, although the same collector cannot make
two overlapping four-microsecond calls with those rounded
bounds. The original files were unchanged.

Default replay now also checks the combined retained
read-call envelopes. Sorting by floor, then ceiling, admits
ties within the floor/ceil clock rounding allowance; a prior
ceiling greater than the next floor plus one microsecond is
incompatible with a serial reader. Direction-local order
checks remain in place. This is a necessary consistency
condition, not reconstruction of the actual polling order,
proof of data authenticity, wire arrival time, or packet
capture completeness. No phase sidecar is required for this
additional negative check.

All eight original IPv4 repeatability runs and all eight later
collector-phase control runs (four with phase traces) reproduce
their prior replay results under the new check; the modified
copy is rejected. The regression constructs a
rehashed overlap from a separate fresh, bounded loopback
acquisition and tests valid rounding ties independently.
