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


## Check the per-file ceiling as well as free space

A shared-pool capacity pass cannot certify that the writer or archive
destination accepts a single file of the required size. Record the
actual output and handoff paths, filesystem maximum file size, applicable
writer/runtime file limits and planned maximum segment size. On Linux,
[`findmnt`](https://www.man7.org/linux/man-pages/man8/findmnt.8.html)
can identify the mount containing the actual directory:

```sh
findmnt --target /actual/output/directory --output TARGET,FSTYPE,SOURCE
```

The mount type alone does not establish every limit or write throughput.
For example, [Microsoft's MS-FSA product behavior note 180](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-fsa/4e3695bd-7574-4f24-a223-b4679c065b63)
gives the FAT32 object size ceiling as 2^32 - 1 bytes (4,294,967,295).
For the run card's illustrative achieved useful rate of 800 Mb/s in one
direction for 30 s, retaining all useful bytes without compression
requires these payload-only lower bounds:

| Representation | Bytes/s | Bytes for 30 s | Below FAT32 per-file ceiling? |
| --- | ---: | ---: | --- |
| Binary | 100,000,000 | 3,000,000,000 | Yes, before overhead |
| Two ASCII hex digits per byte | 200,000,000 | 6,000,000,000 | No |

These are arithmetic examples, not measured throughput or a prescribed
capture format. Even with 6 GB of usable capacity, the second single file
cannot fit. Record headers and other metadata reduce the maximum segment
duration further. An independently qualified compact acquisition that
does not retain full payload bytes has a different storage bound and
must justify its own coverage.

For the existing shakedown, plan any rollover below the stricter verified
limit and retain the ordered segment index, all segment files and
coverage evidence; an overwriting ring is not complete retention. Check
the archive destination separately, even if the recorder succeeded.
An archive copy failure is not network packet loss. Do not discard
original segments until the copied set is verified. If these constraints
cannot be met, withhold comparison rather than shorten one arm only.
This is a manual inventory check, not a new verdict in the existing
shared-pool replay tool.
