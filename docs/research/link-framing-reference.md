# Offline byte-framing reference lengths

This is a preparatory baseline for future OMA Link research, not a new
wire protocol. No data was sent to a network or optical device. Compare
known stuffing methods using exactly the same already-composed opaque
record, including any previously chosen metadata and check bytes.
The original Target A UART framing and the OMA1 UDP envelope are
unchanged. No result is transferred to the matched-link paper.

## Reference boundary and exact count

Cheshire and Baker's basic COBS method removes zero bytes using code
blocks. Its optional terminal full-block optimization (Section III-B)
matters at exact 254-byte run boundaries. For a body split into
nonzero run lengths r_i by its zero bytes, count

    compact encoded octets = body length + 1 + sum(floor(r_i / 254)) - t

where t is 1 if the final run is nonempty and an exact multiple of
254, otherwise 0. The delimiter is excluded. The compact count for
a 254-byte nonzero run is 255; appending a real zero changes it to
257 rather than 256, since that real trailing zero must be represented.
The all-nonzero 508-byte case is 510. Without the documented terminal
optimization, an implementation can require one extra byte in the
exact-multiple case. Neither COBS/ZPE nor COBS/R is measured here.

RFC 1662 Section 4.2 describes the octet transparency stage after
FCS computation. Count one extra octet for each 0x7D, 0x7E and each
other octet enabled by the stated low-32 control-character map.
Use two explicit reference policies, mask zero (minimum) and mask
0xFFFFFFFF (all low-32 controls); the latter reflects the stated
asynchronous default in Section 7.1, without optional extra
high-bit escapes. These are byte-count controls, not full PPP
frames, negotiation, FCS computation or PPP conformance.

| Invented 74-byte body | Compact COBS | Minimum HDLC-like quoting | All low-32 controls |
| --- | ---: | ---: | ---: |
| Repeated 0x41 | 75 | 74 | 74 |
| Repeated 0x7E | 75 | 148 | 148 |
| All zero | 75 | 74 | 148 |
| Values 0 to 73 | 75 | 74 | 106 |

Neither method dominates every short record and policy. COBS has a
bounded variation in expansion, while a low-control-map HDLC-like
reference may be shorter on a particular body. No trace distribution,
delivery probability or execution-time comparison is inferred. The
fixtures do not use or replace the Target A record contents.

## Boundary markers and finite bursts

For M nonempty encoded records totaling S octets, a finite burst with
an opening and closing delimiter has S + M + 1 octets if adjacent
records share a marker; otherwise S + 2M. An empty burst emits none.
For 100 records of 75 encoded octets this gives 7,601 and 7,700,
not 7,600 and 7,700. At an illustrative 250,000 baud with 8N1 (ten
serial bits per octet), serialization alone would be 304.04 ms
or 308.00 ms respectively; the 99 extra markers cost 3.96 ms.
In a long steady burst the per-record costs approach 76 and 77
octets (3.04 and 3.08 ms), not including idle, lookahead, queuing
or receiver processing. This is not measured hardware throughput.

The shared-flag alternative in RFC 1662 Sections 3.1 and 4.4.2
has explicit recovery tradeoffs and a fresh opening flag is
recommended after idle. A boundary deletion, insertions, invalid
records, clock recovery and check failures need a separate bounded
local experiment before selecting a profile. Do not treat the count
advantage as error resilience.

## Reproducibility

Run `pytest -q tests/test_link_framing_reference.py`. The independent
test encoder emits byte blocks rather than using the length formula;
literal boundary vectors and exhaustive short records plus long-run
controls check counts against those actual in-memory bytes.
The method never implements an OMA header, transmits data or accepts
a record as valid. A future experimental OMA protocol requires its
own maintained design review, explicit acceptance bounds and
comparisons to existing methods.

Primary references:

- S. Cheshire and M. Baker, *Consistent Overhead Byte Stuffing*, IEEE/ACM
  Transactions on Networking 7(2), 159-172, 1999,
  [author-hosted paper](https://stuartcheshire.org/papers/COBSforToN.pdf),
  Section III-B and III-C.
- W. Simpson, [RFC 1662: PPP in HDLC-like Framing](https://www.rfc-editor.org/rfc/rfc1662.html),
  Sections 3.1, 4.2, 4.4.2, 4.5.2 and 7.1.

## Independent marker-loss witness

A finite in-memory scanner now independently partitions received octets
by the chosen delimiter. It ignores the preamble before the first
marker, retains only nonempty closed candidates at or below the
declared encoded-body cap, discards oversized candidates through the
next marker, and keeps empty segments and an incomplete tail distinct.
It is not a live receiver, decoder, validity check, timing bound or
memory bound for the entire input/retained corpus.

Three distinct invented bodies of 74 nonzero data bytes (repeated
0x41, 0x42 and 0x43) allow an exact-content oracle. Basic COBS code
0x4B precedes each body, making encoded records 75 octets with
delimiter 0. Minimum RFC 1662-like quoting leaves these particular
bodies at 74 octets with delimiter 0x7E. For this bounded comparison
the encoded caps are 75 (compact COBS for this short body length)
and 148 (maximum doubled quoting for a 74-byte body). Both profiles
use the same intended roster. Initial and final markers are preserved
and one internal marker is deleted at each possible boundary.

| Method | Shared / separate sent octets | Shared: exact intact records | Separate: exact intact records | Shared: merged candidate |
| --- | ---: | ---: | ---: | --- |
| Compact COBS | 229 / 231 | 1 of 3 | 3 of 3 | 150 octets, rejected by cap |
| Minimum octet quoting | 226 / 228 | 1 of 3 | 3 of 3 | 148 octets, within cap but not an intended record |

The shared marker loss merges two encoded bodies. A cap alone may
still admit this merged candidate as the second row shows; it does
not imply successful delivery. Two separate markers at the same
boundary tolerate deletion of exactly one marker in this fixture.
No statement is made about simultaneous errors, a real FCS, general
resynchronization probability, optical BER or reliability at scale.
An inserted zero within the middle COBS body produces four closed
candidates, but only two are complete intended byte sequences. A
separate 10,000-octet over-cap segment and 10,001-octet open tail
control demonstrates that a discarded closed candidate and incomplete
observation do not mean the same thing.

Run `pytest -q tests/test_link_marker_reference.py`. An independent
split-based oracle checks exhaustive short strings at multiple caps,
while the marker-deletion tests compare actual encoded bytes with
their predeclared original record roster. This extends the RFC 1662
Section 4.4.2 tradeoff into a bounded offline control, not the design
of a new wire protocol. At this baseline checkpoint no local OMA Link format had been selected.

## Separate check-byte arithmetic control

The previous marker experiment intentionally did not validate FCS.
For a fixed invented 72-octet pre-check body, compare the two known
check-width options in RFC 1662 Section 3.1 and Appendix C.2/C.3.
Both operate on the decoded body, append the check in low-octet-first
order, and exclude framing markers and transparency bytes. This is
a check arithmetic reference, not PPP frame acceptance, negotiation,
an OMA Link wire format, Target A firmware or an authentication scheme.

For the standard ASCII string 123456789, the computed check octets
are 6E 90 and 26 39 F4 CB for the two- and four-octet alternatives.
The independent test oracle uses the normal polynomial and bit
orientation, rather than the implementation's reflected arithmetic.
A separate exact 72-octet increasing-value fixture tests all 592
single-bit mutations of its 74-octet decoded FCS16 record and all 608
of its 76-octet FCS32 record; every tested mutation fails its respective
residue check. Both unchanged records pass, as does a separately
composed valid record with reversed content: FCS does not establish
expected identity, freshness, duplicate suppression or an error rate.

The actual check bytes participate in subsequent transparency
encoding. The nominal two-octet difference in unstuffed check width
does not always imply two extra transmitted octets for octet quoting.
The following reproducible examples exclude the outer flags:

| Same invented 72-byte body | FCS16 bytes | FCS32 bytes | Compact COBS, 16 / 32 | All-low-control quoting, 16 / 32 |
| --- | --- | --- | ---: | ---: |
| Values 0 to 71 | 57 0D | F7 D4 E0 1D | 75 / 77 | 107 / 109 |
| Repeated 0x37 | 1A 16 | 25 4E F5 57 | 75 / 77 | 76 / 76 |
| Repeated 0xA4 | 67 9E | 1B 15 CE 17 | 75 / 77 | 74 / 79 |

The examples are deliberately selected witnesses, not a representative
traffic distribution. The equal quoted lengths in the middle row
reflect two extra escapes in the narrower check; the five-octet
difference in the last row includes three extra escapes in the wider
check. No comparative multi-bit reliability or general detection
probability is inferred. A future protocol profile must fix which
fields are protected, the decoded length and the expected record
identity independent of the FCS.

Replay with `pytest -q tests/test_link_fcs_reference.py`.

## Incremental input observation

The earlier finite burst scan returns a retained collection and exact
finite byte counts. A local incremental control instead consumes one
octet at a time, emitting at most one closed candidate/empty/oversize
event. A separate state records whether the first marker has been
observed and whether a candidate is pending or being discarded.
After the first byte beyond the configured positive encoded cap,
the scanner clears the candidate and discards all following nonmarkers
until the next marker. No unbounded exact length counter or completed
record history is retained by the scanner.

For either known marker value (0x00 or 0x7E), the independent split
oracle compares every partition of all length-0-through-6 strings
over that marker and two nonmarker byte values, at three positive
caps. This is 167,964 finite combinations. For the previous 229-octet
COBS fixture, all 230 single-cut positions produce exactly the same
three candidates, including an empty intervening chunk. A separate
100,000-octet overflow extension retains zero pending candidate
octets and emits an oversized event only at the next marker.
An open pending or oversized tail at explicit observation end is
reported distinctly and never promoted to a closed candidate; a
new observation must synchronize again.

This is a bounded logical encoded-candidate store, not a bound on
Python object allocation, caller queues, elapsed time, physical input
rate or an end-to-end protocol receiver. A downstream decoder must
qualify the actual length, structure, check bytes and expected identity.
An empty input read is not a delimiter or automatic observation end.
The first experimental wire format and transport are still unselected;
the known-method control does not change Target A or the matched-link
study. Run `pytest -q tests/test_link_incremental_marker.py`.

## Selected follow-on experiment

The separately specified [OMA Link P1 profile](oma-link-p1.md) uses these
controls as references. The known-method comparisons above remain distinct
from the selected finite in-memory profile and any physical test.
