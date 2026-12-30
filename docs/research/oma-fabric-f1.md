# OMA Fabric F1 - bounded application-overlay reference

F1 is an experimental application-level protocol above an ordered reliable
byte stream. This first reference is entirely in memory. It does not replace
IP, define a new Internet standard, reserve an IP protocol number, implement
QUIC, provide authentication or establish network performance.

## Record format

All multibyte integers are unsigned big-endian. Header is 10 octets:

| Offset | Octets | Field |
| --- | ---: | --- |
| 0 | 1 | Version 1 |
| 1 | 1 | Kind 1 request, 2 result |
| 2 | 2 | Logical selector |
| 4 | 4 | Correlation ID |
| 8 | 2 | Body length |

Requests carry 1-64 octets; results carry 2-65 octets (fixture tag followed
by the exact request body). Total record lengths are 11-74 and 12-75.
For example, selector 0x0102, correlation 0x01020304, payload 00:

- Request: `0101010201020304000100`
- Result: `01020102010203040002a100`

These are application records, not Ethernet/IP/transport frames. The tag
is a deterministic fixture marker, not cryptographic identity or real
endpoint authentication.

## Matched dispatch and acceptance

Two fixed read-only fixtures use selectors 0x0102 (tag A1) and 0x0304
(tag B2). A direct branch and immutable static mapping invoke exactly the
same handlers; unknown selectors yield no successful response. Both arms
have the same bytes, intended workload and stream semantics. No retries,
discovery, routing of IP packets or automatic fallback.

A separate immutable 1-256-entry intended roster declares each distinct
correlation ID, expected selector, expected fixture tag and exact payload.
The roster accepts only the two independent declared selector/tag pairs;
the wire parser may still represent an unknown uint16 selector so that
dispatch can reject it explicitly. This separation prevents an unsupported
selector or swapped tag from becoming a successful receipt simply because
a caller declares it. In the initial implementation, a roster with
selector 0xffff and tag A1 could wrongly credit a fabricated matching
result even though both dispatch arms returned no result. The regression
exercises all 65,536 selector values with both tags (131,072 pairs);
only the two declared pairs can enter the acceptance roster.

The in-memory constructor boundary also requires exact validated
`Record` and `Expected` instances. A mutable shape-compatible request
previously passed the expected-record constructor, then changed its
selector to 0xffff after validation. Both dispatch arms returned no
result, but the receipt book credited the matching constructed result.
A shape-compatible roster entry could also skip expected-record
validation. Both inputs are now rejected, and shape-compatible receipt
objects cannot be counted in place of validated records. These are
local input-contract controls, not authentication or protection against
arbitrary code modifying process memory.

Only an exact matching result counts as unique; duplicates add no useful
delivery, wrong-tag or altered results are rejected, and an absent receipt
remains missing. The decoder is direction-specific, accepts fragmented or
coalesced reads, and delivers records synchronously one at a time without
retaining an unbounded history. An empty chunk is not end of stream.
An invalid header is terminal; explicit end with an incomplete record is
truncation. No post-error dispatch or recovery is attempted. Pending bytes
are bounded by 75; prior complete events survive an invalid successor.
A delivery callback failure invalidates continued parsing separately.
No replay protection or timing guarantee follows from these controls.

## Reproducible comparison

Run:

```sh
pytest -q tests/test_fabric_f1.py
```

A finite independent roster spans both selectors and all payload lengths
1-64. An independent struct-based oracle verifies exact records and both
arms' expected responses, rather than trusting round-trip symmetry.
The following counts are deterministic application-level controls, not
measured throughput or wire traffic:

| Quantity | Direct | F1 static map |
| --- | ---: | ---: |
| Declared requests | 128 | 128 |
| Exact unique responses | 128 | 128 |
| Independent request body octets | 4,160 | 4,160 |
| Encoded request octets | 5,440 | 5,440 |
| Encoded response octets | 5,568 | 5,568 |
| Total application octets | 11,008 | 11,008 |

Comparative framing overhead is identical by construction; echo bytes
are not counted as independent useful work. The largest fixture exchanges
149 application octets for a 64-octet request. Tests additionally exercise
11,264 single-cut request/result cases with an empty read, coalesced
records, wrong-tag results, duplicate receipts, malformed and truncated
headers, and 34 mixed-stream split positions with a valid record before
an invalid successor. Five unsigned correlation boundary literals include
0x80000001 and 0xffffffff. No measured timing, network or hardware result.

## Prior art and next experiment

An ordered transport need not preserve application-record boundaries
([RFC 9000 section 2.2](https://www.rfc-editor.org/rfc/rfc9000.html#section-2.2));
transport acknowledgement is not proof of accepted application service
([section 13.1](https://www.rfc-editor.org/rfc/rfc9000.html#section-13.1)).
Logical flow identifiers and response correlation already exist in
[RFC 9221 section 5.1](https://www.rfc-editor.org/rfc/rfc9221.html#section-5.1)
and [RFC 9110 section 7.5](https://www.rfc-editor.org/rfc/rfc9110.html#section-7.5).
For future actual networking, retain standard authenticated, congestion-
controlled transport; do not implement unregulated raw UDP
([RFC 8085 section 3.1](https://www.rfc-editor.org/rfc/rfc8085.html#section-3.1)).
No new standards or superiority claims follow merely from field names.

A future timing experiment must use the same predeclared offer roster,
transport, connection lifetime and exact accepted-response criterion for
both arms. Report by selector and across balanced and mirrored mixes,
including unsent offers, late receipts, missing receipts and incomplete
observation separately. Compare dispatch-only cost separately from
end-to-end delivery. Do not interpret equal byte counts as equal latency.

### Retain the time before admission

A fixed offer schedule must not silently become response-paced when the
outstanding-request slots fill. Schroeder, Wierman and Harchol-Balter,
[NSDI 2006, Sections 1-2](https://www.usenix.org/legacy/events/nsdi06/tech/full_papers/schroeder/schroeder_html/index.html),
show why independent arrivals and completion-triggered arrivals are
different workload models. A response-paced experiment may be useful
for a different service question, but it is not the same fixed workload.

An invented, integer-time FIFO control isolates the timing boundary
without changing an F1 record or using a transport. Predeclare 128
offers at 1,000 microsecond intervals, one outstanding slot and a
200 microsecond service duration. Compare an unstalled trace with one
where offer 64 takes an extra 20,000 microseconds. In both traces
retain every exact receipt. The following recurrence, with zero-based
index i and initial previous receipt zero, reproduces the result:

- Scheduled offer S(i) = 1,000 * i.
- Admitted time A(i) = max(S(i), previous receipt).
- Receipt R(i) = A(i) + 200 + D(i), where D(63) = 20,000 in
  the stalled trace and D(i) = 0 otherwise.

For each full trace calculate nearest-rank p99 (rank 127 of 128,
ascending) separately for R-S and R-A. Count values strictly greater
than an illustrative 5,000 microsecond deadline.

| Synthetic trace | Clock origin | p99 (ms) | Late of 128 | Final receipt (ms) |
| --- | --- | ---: | ---: | ---: |
| Unstalled | Scheduled offer | 0.2 | 0 | 127.2 |
| Unstalled | Slot admission | 0.2 | 0 | 127.2 |
| One stall | Scheduled offer | 19.4 | 19 | 127.2 |
| One stall | Slot admission | 0.2 | 1 | 127.2 |

In the stalled trace, offers 64-82 miss their scheduled deadline;
only offer 64 misses the admission-relative diagnostic deadline.
The final receipt time and count are identical across traces. The
stall is an arbitrary control, not a measured dispatch delay,
and 5 ms is not an F1 acceptance target. The 97-fold p99 difference
between clocks in this example only quantifies the constructed
counterexample, not an expected real overlay penalty.

The future harness should retain due time, actual admission and
first exact receipt on one monotonic client clock, with identical
offer IDs and planned due times in both arms. Record actual admission
lag and admission-relative latency separately; the offered workload's
end-to-end latency includes both. Do not rebase the deadline when an
offer is admitted late. For an incomplete capture, distinguish offers
whose due time has not arrived, absent admissions, and admitted
offers without a receipt. If the scheduled deadline has not yet
elapsed, the deadline outcome is unresolved, not passed. Report late
receipts and matured missing deadlines separately from incomplete
observations. Never calculate a full-roster latency percentile by
silently omitting missing or unresolved receipts.

This control uses no actual F1 dispatch, sockets, network paths or
hardware. It supplies a check for future measurement methodology,
not a timing result for either protocol arm.

F1 is distinct from OMA Link P1, Target A, the physical Optical
Communication Fabric and the frozen matched-link simulation.
