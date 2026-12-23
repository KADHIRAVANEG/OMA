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
