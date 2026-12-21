# Screen storage before the first Gigabit shakedown

Make this inventory for the actual logger outputs, including both receiver
directions, meter exports, and any scratch or raw-to-processed copies that
coexist. Record the output paths, shared capacity pools, and when each file
appears. Give files sharing a filesystem or tighter shared quota one joint
budget; two directories need not provide two budgets. For independently
constrained or overlapping quotas, also check each tighter constraint separately.

- Use bytes writable to the capture process at the planned destination,
  allowing for quotas and already existing data. Reserve unallocated space
  for file allocation rounding, metadata, and other writers. Check inode
  availability separately. Sum retained outputs across the full roster,
  not just one accepted window; include failed-run files and exports retained
  until the archive is verified.
- Bound encoded bytes per saved record and fixed bytes, including separators,
  headers, and all rollover file headers. Use a justified upper bound on
  inbound logger records, not the number of datagrams sent or unique records
  received; duplication and out-of-window records can enlarge the log. A
  verified recorder stop cap can bound size but can also truncate evidence.
  Record an unknown bound as JSON null. Do not credit compression without
  a justified worst-case bound.
- Verify the actual writer with a representative shakedown. Check file
  growth and storage at each destination, write errors, whether buffered
  records flush, any cap or rotation/truncation, and receiver/drop
  diagnostics. A passing byte budget does not prove write throughput,
  durable retention, or complete capture, and never qualifies service.

Replay an **invented** shared-pool example:

```sh
PYTHONPATH=src python -m oma.pilot_storage_io docs/research/pilot-storage-synthetic.json
```

Each receiver's declared bound is 345,604,096 bytes; the meter's is
1,284,096 bytes. The 692,492,288-byte envelope exceeds the single
650,000,000-byte usable budget by 42,492,288 bytes even though each receiver
would fit in isolation. This means the declared envelopes do not all fit;
it does not predict the actual number of bytes written. If an unbounded
file remains and the other bounded files fit, the outcome is indeterminate.
The reported bounded-file subtotal excludes unknown files entirely. These
numbers are examples, not hardware or logger specifications.
