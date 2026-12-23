# Bidirectional payload-fidelity rehearsal

The two-message size check does not exercise a multi-record, two-direction
retention path. And a valid CRC and length establish internal record
consistency, not a match with a predeclared application payload. The following
control queues one anonymous Unix datagram on each side before receiving
either. It constructs a separate expected sequence and deterministic
payload for each direction; a reverse-direction control changes one payload
byte and recomputes its frame CRC. No IP addresses are used.

On Linux from the repository root, choose a fresh directory for each run:

```sh
export PYTHONPATH=src
python -m oma.pilot_local_duplex /tmp/oma-exact \
  --count 4096 --size 1448 --case exact
python -m oma.pilot_local_duplex /tmp/oma-fault \
  --count 4096 --size 1448 --case reverse-payload-fault
python -m oma.pilot_local_duplex /tmp/oma-fault \
  --count 4096 --size 1448 --case reverse-payload-fault --replay
```

The replay reads the sender-attempt CSV and raw receipt bundle for each
direction and regenerates the declared payload plan. A match requires the
whole record, one unique record per expected sequence, matching scope,
successful send returns, and no omitted or additional observations.
A clean sender return alone is insufficient. Replay detects inconsistent
raw bundle hashes; these files are not signed records or independent
attestation.

## Observed local controls

Both commands were executed on Linux on 23 December 2026, then replayed from
their retained files in fresh processes. The JSON summaries were byte-identical
between acquisition and replay. Counts below are software observations with
a deliberately injected fault, not Ethernet or optical measurements.

| Control | Direction | Send returns accepted | Retained frames | Exact unique frames | Exact useful octets |
| --- | --- | ---: | ---: | ---: | ---: |
| Exact | Forward | 4096 | 4096 | 4096 | 5,931,008 |
| Exact | Reverse | 4096 | 4096 | 4096 | 5,931,008 |
| Recomputed CRC | Forward | 4096 | 4096 | 4096 | 5,931,008 |
| Recomputed CRC | Reverse | 4096 | 4096 | 4095 | 5,929,560 |

The exact case reports both directions matched. The injected control
does not, despite all send-return lengths and all frame CRCs passing.
The difference is one full 1448-octet application payload. A rejected
record is not counted as useful delivered data. Neither case qualifies
physical service.

## Limit

This is a finite, sequentially drained Linux-local control with at most 4096
frames per direction. It does not maintain an offered rate, capture a
complete loaded meter window, exercise two independent hosts or measure
energy, link errors, Ethernet latency or throughput. The timestamp brackets
application receive calls, not wire arrivals. The file format, cap and in-memory
replay are deliberately unchanged from the small-receipt path; a full loaded
leg still needs a separately qualified acquisition method. A socket or file
failure aborts rather than publishing a successful whole-run summary.

See the [operator run card](pilot-operator-run-card.md) for the actual bench
entry gates. Do not apply this control's pass to copper/fiber or 32 Gb/s.

## Preserve payload evidence during normalization

With the local control recipe predeclared, an optional strict normalizer
marks a record valid only when both its CRC and exact planned payload pass.
The recipe uses ASCII `local-duplex:<stream>:<sequence>` (decimal integers,
no trailing newline) as input to SHAKE-256 with the planned number of output
octets. This is a deterministic experiment pattern, not authentication.
The existing OMA1 bytes and default CRC-only normalization remain unchanged.
Specify the option from the frozen plan, never by taking the observed
payload length or guessing a recipe for arbitrary traffic.

For the retained reverse-fault directory above:

```sh
python -m oma.pilot_receipt_bundle_io /tmp/oma-fault/reverse \
  --capture local-duplex-reverse-payload-fault --direction reverse \
  --epoch local-monotonic --stream-id 18 --local-duplex-payload-octets 1448
```

The raw digest is checked before normalization. The same verified bytes are
then checked for exact payload content; the local replay no longer reads the
raw file a second time to perform the content comparison. Both modes retain
failed rows and preserve their receiver-window timestamps. The existing
integrity column does not distinguish the cause of failure; retain the raw
bytes to diagnose CRC, length and payload mismatches separately.

Replayed the same previously acquired 4096-frame reverse-fault file on
23 December 2026 through the existing streaming bitmap receiver audit.
Used a diagnostic interval spanning the retained application reads, with no
claim of independently complete capture. The planned sequence roster and
payload length are identical in both arms.

| Replay | Validity criterion | Rows marked failed | Useful bit bounds |
| --- | --- | ---: | ---: |
| CRC-only | Valid CRC; receiver checks size | 0 | 47,448,064–47,448,064 |
| Planned payload | Valid CRC and exact expected bytes | 1 (sequence 4095) | 47,436,480–47,448,064 |

The upper bound remains the whole offered roster when capture completeness is
not established; absent evidence cannot prove the wrong record was never
also delivered in correct form. The strict result lowers confirmed useful
bits by 11,584. The original two-direction replay summaries remain unchanged.
This control shows how a CRC-consistent but unintended payload can distort a
receipt-derived lower bound. It does not qualify a bench collector or prove
physical bit errors, independently complete coverage, ordering, or power.
