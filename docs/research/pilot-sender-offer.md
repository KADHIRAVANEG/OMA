# Audit the application's offered roster before interpreting receiver gaps

Use this optional offline check with the OMA1 fixed-payload pilot profile.
Freeze the capture, direction, stream ID, useful payload size and half-open
sequence range separately from the sender's application ledger. Record one
actual send attempt per planned packet, even when the attempt fails. Keep the
submitted datagram octets and either its returned count, a known error, or
an unknown result. Never derive offered packets from receiver receipts.
For an explanation of the return boundary, see [Linux send(2)](https://man7.org/linux/man-pages/man2/send.2.html).
The full-size application return does not show wire transmission, time,
pacing, receiver delivery or service.

```sh
PYTHONPATH=src python -m oma.sender_offer_io \
  docs/research/fixtures/pilot-sender-offer-synthetic.csv \
  --capture synthetic --direction forward --stream-id 7 \
  --first-seq 100 --end-seq 106 --useful-octets 4
```

The invented ledger has one exact 28-octet application return (4 useful +
24 framing octets), a short return, a known error, an unknown result, a
missing attempt row, and a self-consistent 29-octet return for the wrong
datagram size. The latter does not satisfy the planned profile. The check
preserves the distinction and does not label any of those observations
as an optical or copper drop. It rejects duplicate attempts rather than
guessing which retry represents the frozen workload.

Only a complete exact-size offer emits the original planned span through
`--sender-csv`, in the format consumed by the [receiver audit](pilot-receiver-evidence.md).
If export is refused, keep the report and the original plan; do not trim
the denominator and rerun the receiver check as if the comparison matched.
Keep the scope and original ledger beside the CSV, which encodes ranges only.
This small replay has a 100,000-row limit and starts neither a sender nor
a receiver. The result does not authenticate the ledger or align its rows
to a meter window.

## Replay both sides locally before the bench

On Linux, run the two-message control on an anonymous Unix-domain pair.
It has no network address, physical device, or meter input. Each case
retains the actual application send counts in `sender-attempts.csv` and the
received bytes in a [receipt bundle](pilot-raw-receipts.md#keep-report-and-raw-file-together).

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
python -m oma.pilot_local_offer "$scratch/exact" --case exact
python -m oma.pilot_local_offer "$scratch/wrong" --case wrong-size
```

The exact case records two 28-octet returns and exposes the original span
[100, 102). The wrong-size case changes only the second useful payload from
four to five octets. Linux accepts all 29 submitted bytes, and the receiver
gets a CRC-valid frame, but the sender audit withholds the planned span.
Both cases retain two received rows; neither establishes network service.
This differs from the local truncation control, which deliberately clips
one frame during receive. If the local command fails, preserve the small
directory for diagnosis; do not infer a paired result from a partial artifact.

To inspect the two raw sides, replay the exact sender CSV and receipt bundle:

```sh
python -m oma.sender_offer_io "$scratch/exact/sender-attempts.csv" \
  --capture local-offer-exact --direction forward --stream-id 17 \
  --first-seq 100 --end-seq 102 --useful-octets 4 --sender-csv
python -m oma.pilot_receipt_bundle_io "$scratch/exact" \
  --capture local-offer-exact --direction forward --epoch local-monotonic --stream-id 17
```

Keep local timestamps out of a meter comparison. This checks software handoff
only; application counts are not line rate or measurements of energy or loss.
