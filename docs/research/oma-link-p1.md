# OMA Link P1 - local experimental profile

P1 is a maintainer-approved local record experiment, selected on 28
December 2026 after the [known framing controls](link-framing-reference.md).
It is not a published standard, proof of novelty, PPP implementation,
physical link, authenticated session or replacement for Internet protocols.
The [OMA Fabric F1](oma-fabric-f1.md) offline application overlay is a
separate research track.
Target A's UART framing, OMA1 UDP, and the frozen 32 Gb/s matched-link
comparison are unchanged.

## Declared observation and record format

One sender and one receiver, one predeclared nonzero 32-bit epoch,
one finite roster of 1 to 256 independently expected DATA records,
numbered consecutively from 0 through N-1 without wrap. Each expected
payload consists of 1 to 64 immutable octets. The epoch is an experiment
label, not an authenticated nonce; reuse across restarts can collide.
No negotiation, retries, acknowledgments, encryption, flow control or
physical/network I/O is specified.

| Decoded offset (zero-based) | Octets | Meaning |
| --- | ---: | --- |
| 0 | 1 | Version, 0x01 |
| 1 | 1 | DATA type, 0x01 |
| 2-3 | 2 | Payload length, unsigned big-endian |
| 4-7 | 4 | Epoch, unsigned big-endian |
| 8-11 | 4 | Sequence, unsigned big-endian |
| 12 through 11+L | L | Payload |
| 12+L through 15+L | 4 | FCS32, low octet first |

The FCS is the complemented reflected CRC-32 of header and payload,
using arithmetic from RFC 1662 Appendix C.3. With Python's complemented
CRC convention, the complete decoded record has residual 0x2144DF1C.
A valid FCS is necessary, not proof of identity or authenticity.

Use basic COBS over the complete decoded record. At most 80 decoded
octets excludes the 254-octet full-block edge case, so its encoded
length is exactly L+17. Prepend and append a zero marker separately to
every record. A transmitter never shares markers of adjacent records.

| Payload (octets) | Decoded | COBS | Wire including markers |
| ---: | ---: | ---: | ---: |
| 1 | 17 | 18 | 20 |
| 16 | 32 | 33 | 35 |
| 32 | 48 | 49 | 51 |
| 64 | 80 | 81 | 83 |

A hypothetical 250,000 baud, 8N1 channel would serialize 83 octets in
3.32 ms, giving an ideal payload ceiling of 154,216.87 bit/s at L=64
(77.108% octet efficiency; 61.687% of serialized line bits). This
ignores idle, processing and queuing and is not measured. P1 is not
the Target A rate or the 32 Gb/s model.

## Receiver and evidence contract

The incremental scanner retains at most 81 pending encoded octets;
after overflow it discards until the next marker. An empty segment or
empty input chunk yields no data receipt (a closed empty segment has
an explicit diagnostic event). Data before the first marker is not
a candidate. At a closed nonempty candidate, check:

1. Valid canonical COBS, decoded length 17 to 80.
2. FCS32 and exact declared payload length.
3. Version/type, expected epoch, and sequence within the roster.
4. Exact content against the independently declared expectation.

Freeze the roster at setup into an immutable tuple; reject mutable
payloads or implicit conversions such as an integer to bytes. The same
fixed tuple determines the missing denominator. Only a correct first
receipt sets a bit in the 256-slot bitmap. A lower sequence than the
highest previously accepted counts as a reordered first receipt; a
duplicate does not add a unique receipt. A rejected candidate consumes
no slot. End the observation explicitly, report missing = declared -
unique, and report the scanner's unsynchronized, between-markers,
pending or discarding tail separately. Ending never promotes the tail
to a receipt; use a new receiver for another observation.

The decoder returns at most one diagnostic event per octet. It does
not retain an event history or unbounded error/duplicate counter.
Expected payloads are bounded to 16,384 logical octets; these limits
do not specify Python process memory, elapsed time or caller queues.
A caller that records events must manage its own bounds and evidence.
This is exact-content observation, not an ordered-delivery guarantee.

## Reproduction

Run from the checkout with the development dependencies:

```sh
python -m pytest -q tests/test_link_p1.py
```

The independent test encoder uses a different COBS construction and
bit-by-bit FCS arithmetic. It tests 320 payload/length cases plus
literal reviewed wire vectors, resealed wrong fields/content, missing
and reordered records, duplicate receipts, roster mutation, full roster,
malformed COBS, overflow and explicit observation end. In particular,
for epoch 0x01020304, sequence 0 and one zero payload octet, the expected
wire bytes are:

```text
000301010601010203040101010105e3f3a25900
```

One invented three-record observation rejects a wrong FCS, resealed
wrong length/type/version/epoch, out-of-range ID and correct-FCS wrong
payload. Subsequently 2, 0, duplicate 0, 1 gives 3 unique, 2 reordered
unique, 1 duplicate event and 0 missing. This is a reproducible in-memory
control, not a physical error rate. A single removed intermediate
marker between two separately delimited intact records preserves their
two candidates in the finite fixture; this is not general fault recovery.

### Prior methods

- S. Cheshire and M. Baker, [Consistent Overhead Byte Stuffing](https://stuartcheshire.org/papers/COBSforToN.pdf), Sections III-B/C, known stuffing method.
- IETF [RFC 1662](https://www.rfc-editor.org/rfc/rfc1662.html), Section 3.1 and Appendix C.3, delimiter and FCS reference only.
- IETF [RFC 1982](https://www.rfc-editor.org/rfc/rfc1982.html), Section 3.2, motivates avoiding ambiguous wrap comparison in this finite experiment.

An independently implemented endpoint, device timing and matched
service benchmarks are future work. No hardware or network result
is claimed here.

For independent whole-record decoding and the 320-case equal-body
COBS versus octet-quote comparison, see
[framing replay](oma-link-p1-framing-replay.md).


## Fault localization in a finite record stream

An independent four-record fixture uses payload lengths 1, 16, 32 and
64, distinct content and sequence IDs 0-3. Its encoded stream contains
189 octets. Sweep each possible single-octet deletion and each possible
single inserted zero marker (including both stream ends). The expected
unique IDs are declared independently from the injected position, not
deduced from the decoder's totals.

| Fault plan | Cases | All four delivered | Exactly one missing |
| --- | ---: | ---: | ---: |
| Delete one octet | 189 | 6 | 183 |
| Insert zero at a byte boundary | 190 | 13 | 177 |

The six harmless deletions are the two markers at each of three
inter-record boundaries, considered separately: the other marker
remains. Losing the initial or final marker loses its respective record;
the final deletion leaves a pending tail. The 181 encoded-interior
deletions each lose only the affected record in this fixture. Inserted
markers between encoded octets lose that record in 177 cases, whereas
the remaining 13 positions preserve all four. Exact unique receipts,
missing counts, duplicate exclusion and terminal tail are checked.

Two further controls delete both markers between 16- and 31-octet
payload records (81 encoded octets combined), and between 16- and
32-octet payload records (82 combined). The first closes with an FCS
rejection for that particular content; the second exceeds the scanner
cap. Both then accept the separate intact third record. No generalized
FCS guarantee follows from the first example.

Reproduce with `pytest -q tests/test_link_p1.py -k 'finite_stream_single or double_boundary_loss_at_exact_cap'`.
These are exhaustively enumerated positions in one declared finite
stream and two additional deterministic boundary controls, not sampled
physical errors, a BER estimate, timing, or general fault tolerance.
