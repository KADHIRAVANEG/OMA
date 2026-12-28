# OMA Link P1 independent complete-record and framing replay

The [P1 profile](oma-link-p1.md) has a bounded incremental receiver.
This follow-on checks intact individual records with a structurally
different, whole-record decoder. It does not reuse the P1 decoder,
marker scanner or FCS functions. It consumes COBS code blocks through
an iterator, unpacks the header with an explicit network-order structure,
and computes the CRC with the normal polynomial and reflected input
and result. The complete decoder verifies the structural envelope,
not the independently declared experiment roster.

An accepted structural decode of payload B at slot zero does not count
as delivery when that slot expects payload A. The independent decoder
refuses each truncated prefix of one 83-octet declared fixture and all
648 single-bit mutations of its encoded interior. Resealed invalid
version, type, payload length, zero epoch and out-of-range sequence
are separately rejected. These deterministic controls do not establish
a physical CRC failure probability or a deployed independent endpoint.

## Matched decoded-body comparison

Use 64 lengths (1 through 64 octets) and five deterministic payload
patterns per length: all zeros, all 0xFF, increasing octets, alternating
zero/flag and an arithmetic sequence. Epoch = 0x01020304;
sequence = payload length minus one. These are 320 individual
fixtures, not one receiver observation, not real traffic and not a
statistically sampled distribution.

The actual P1 encoder and the independent decoder must agree on
every declared input. The comparison constructs the identical decoded
header, payload and independent FCS for both octet-quote arms.
Each arm has two explicit markers, with no sharing. Reference quoting
uses RFC 1662 Section 4.2 with ACCM zero or 0xFFFFFFFF (all low-32
control characters), without PPP headers, negotiation or FCS changes.
The quote wire bytes are explicitly generated, independently unquoted
and reconciled with the [known length control](link-framing-reference.md).
Thus the only compared difference is transparency overhead for equal
decoded bodies and boundary counts, not overall PPP or network service.

| Payload at 64 octets | P1 wire octets | Minimum quoting | All low-32 quoting |
| --- | ---: | ---: | ---: |
| All zero | 83 | 82 | 156 |
| All 0xFF | 83 | 82 | 92 |
| Ramp | 83 | 82 | 124 |
| Alternate zero/flag | 83 | 114 | 156 |
| Arithmetic | 83 | 82 | 100 |

| Across all 320 fixtures | P1 | Minimum quoting | All low-32 quoting |
| --- | ---: | ---: | ---: |
| Payload octets | 10,400 | 10,400 | 10,400 |
| Wire octets | 16,480 | 17,211 | 25,850 |
| P1 strictly shorter (fixture count) | - | 61 | 320 |
| P1 equal | - | 27 | 0 |
| P1 strictly longer | - | 232 | 0 |

P1 has fewer aggregate octets in this artificial roster (731 fewer
than minimum quoting) even though it is longer in 232 of the 320
individual minimum-quote cases. The high expansion of selected
flag-rich records dominates the aggregate. No universal P1 advantage,
real workload distribution, actual elapsed time, energy, physical
interoperability or application-throughput result is inferred.
P1's COBS payload-dependent lengths remain fixed at L+19 for
this profile.

## Reproduce

From the checkout, with Python 3.12 or later:

```sh
PYTHONPATH="$PWD/src" python -B -S -P -m oma.link_p1_replay --output /tmp/p1-replay.json
python -m pytest -q tests/test_link_p1_replay.py
```

The emitted JSON has 320 rows with explicit pattern, length and
all three wire counts. Expected SHA-256:
`5baa68676f53129484b792f643f46f10382966abb22143afe7a13ee864ee2dab`.
The byte-stable report test verifies the digest and exact aggregate
counts. This is a deterministic synthetic comparison separate from
Target A, OMA Fabric, and the frozen matched-link study.
