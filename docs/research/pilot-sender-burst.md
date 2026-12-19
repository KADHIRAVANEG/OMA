# A shared mean rate does not match sender burstiness

A pair of copper and fiber trials can report the same goodput despite
different pacing. Screen offered traffic independently from the
[receiver delivery evidence](pilot-receiver-evidence.md) and the
[Ethernet serialization ceiling](pilot-ethernet-ceiling.md). This screen
can find a workload mismatch; it cannot attribute a watt difference to
bursting or establish delivered service.

Before collecting traces, specify one direction, a payload definition, a
profile, a common observation boundary, a window width and a payload cap.
Include concurrent streams sharing that direction in the same trace.
Label packet keys so the normalizer can identify duplicate reports without
dropping distinct events at the same time. Capture the complete offered
stream, including zero-traffic intervals. Use equally long complete
captures, predeclare how repeated blocks are selected, and separately
qualify receiver service and align the accepted power meter windows.
Equal offered bytes do not substitute for any of those checks.

Only scan windows fully inside accepted capture coverage. For an event
whose integer-microsecond time is bounded by [lo, hi], a half-open
window [s, s+W) possibly contains it for integer starts lo−W+1 through hi
and certainly contains it for starts hi−W+1 through lo. Weight these ranges
by useful bytes and sweep entry and exit points. The maximum certain sum
is a lower bound on the peak; the maximum possible sum bounds it from
above. The lower bound need not be tight. Do not count events exactly at
the right endpoint or treat an uncertain capture edge as complete data.
Keep quantization and uncertainty inside the supplied bounds; shared
clock error may widen the result if not modeled. The integer time grid
must be fine enough for the declared profile; this does not bound
arbitrary sub-tick windows.

A capture passes the cap only when its upper bound is at most the
threshold; it fails if its lower bound exceeds it. Otherwise withhold
the result. Two passes demonstrate a shared envelope at the chosen
scale, not identical traffic, on-wire conformity or equal received rate.

[Linux timestamp documentation](https://docs.kernel.org/networking/timestamping.html)
distinguishes pre-scheduler, driver and hardware observation points.
Completion reports may be batched; receiver timestamps cannot substitute
for sender evidence. Record offload settings and verify whether each sender
event means one datagram at the named boundary. Record per-stream rate,
pacing mode and timer with [iperf3 settings](https://software.es.net/iperf/invoking.html);
a configured send rate is not a timestamp trace.

## Synthetic counterexample

```sh
python -m oma.sender_burst_io docs/research/fixtures/sender-burst-synthetic.json
```

Both 2 ms captures contain 2,048 useful bytes (8.192 Mb/s mean); each of
their two aligned 1 ms buckets contains 1,024 bytes. With the supplied
±2 µs timing bounds, the maximum over sliding 1 ms windows is bounded by
1,024–1,280 bytes for the smooth trace and exactly 2,048 bytes for the
clustered trace. Against the invented 1,536-byte cap only the smooth trace
passes. Neither trace came from hardware.

A separate [joint-direction check](pilot-duplex-phase.md) can detect phase
differences even when both marginal screens agree.
