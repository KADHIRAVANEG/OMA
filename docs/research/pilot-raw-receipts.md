# Normalize raw application receipts for the Gigabit pilot

This optional offline path links application-delivered datagram bytes to the
[timestamped receipt audit](pilot-receiver-window.md). It starts no sender or
recorder. It does not interpret NIC or wire timestamps, prove coverage, or
establish that this framing and logger can operate at the target rate.

The experimental OMA1 layout is 4 tag octets, 8 stream-ID octets, 8 sequence
octets, 1–1448 useful payload octets, then 4 CRC-32 octets, using network
byte order for integers. The CRC covers the tag through the useful payload.
The 24 framing octets count toward the UDP payload on the wire but not useful
delivery. The 1472-octet UDP payload cap is a design choice; confirm the
actual path MTU, encapsulation and profile separately. Reserve a different
stream ID for each capture and direction, and never reuse sequence IDs
inside its frozen sender range. The CRC checks accidental corruption;
it is not authentication, a PHY bit-error measurement or a proof of loss.

Supply one ordered scope per CSV with explicit capture, direction and clock
epoch. A recorder must retain full application datagram bytes, not an
IP/UDP header, a shortened prefix, or a GRO buffer containing several
logical datagrams. Preserve capture errors and dropped records alongside the
raw file. Independently justify the arrival-time bounds on the audit timebase.
The normalizer preserves duplicates and failed CRCs, marks only the frame's
useful byte count, and rejects mixed stream/scope, malformed frames and
exports exceeding the specified row bound rather than emitting a partial file.
A failed CRC leaves metadata untrusted; such a row contributes no useful bits.
A CRC check alone does not verify that bytes match the offered payload. For
the declared deterministic local-control recipe, see the [exact-payload
normalization control](pilot-local-duplex.md#preserve-payload-evidence-during-normalization).

Replay the invented control:

```sh
export PYTHONPATH=src
python -m oma.pilot_frame_io docs/research/fixtures/pilot-frame-synthetic.csv \
  --capture synthetic --direction forward --epoch sim --stream-id 7 --max-rows 10 \
  > /tmp/oma-synthetic-receipts.csv
python -m oma.receiver_window_io /tmp/oma-synthetic-receipts.csv \
  --capture synthetic --direction forward --epoch sim --start-us 1000 --end-us 2000 \
  --first-seq 100 --end-seq 104 --useful-octets 4 --complete-capture
```

In this fabricated, complete-by-construction file, one verified delivery is
definitely in the interval, one uncertain at the first edge, one failed its
CRC, and the valid packet at the excluded endpoint contributes nothing.
The duplicate adds no bits. The result is 32–64 useful bits. Leave off
`--complete-capture` for an export without independent positive coverage
evidence; the same example then gives 32–128 useful bits. Neither result
qualifies service or records physical evidence.

## Record the export's own exclusions

A small shakedown adapter can write this raw schema using
`oma.pilot_receipt_writer.RawReceiptWriter` around an already opened text
destination. It must provide application-delivered bytes with justified
timestamp bounds and explicitly label each record as one logical datagram,
truncated, or unresolved. The writer does not infer that state from length,
reconstruct coalesced datagrams, or launch a receiver.

Retain the recorder report with the raw CSV and the run identity, boundary
source, clock evidence and host drop diagnostics. The report accounts for
written observations, truncation, unresolved boundaries, incompatible
length, records beyond the row cap, and a failed row write. It sees only
calls to the writer, not observations lost before those calls. Exactly
filling the cap is not evidence of an extra record being discarded.

A short write or flush error leaves the export faulted even when earlier
rows look complete. Preserve it as a failed artifact. Flush success does not
verify file close, durable retention or capture coverage and never authorizes
the audit's `--complete-capture` option. Budget CSV hex at two characters per
saved datagram octet plus other fields and coexisting files using the
[storage screen](pilot-capture-storage.md).

## Keep report and raw file together

For a small file-backed shakedown, wrap the adapter's bounded observations
in `RawObservation` and use `write_bundle` from
`oma.pilot_receipt_bundle`. Supply a new directory, the independently frozen
`ReceiptScope`, and the application observations. The writer does not replace
an existing directory. It records the report only after the raw file closes;
a partial run without a valid report remains a failed artifact. Keep
`raw-receipts.csv` and `writer-report.json` together.

Replay a retained bundle against the independent run sheet, not values copied
from the report:

```sh
PYTHONPATH=src python -m oma.pilot_receipt_bundle_io /path/to/retained-bundle \
  --capture run-01-a --direction forward --epoch common-clock-v1 --stream-id 7
```

The replay checks byte length, digest, row count, writer counters, and the
expected identity before emitting normalized CSV. Retain the report with
any output and review exclusions; the output itself contains only rows that
were written. The raw input is limited to 16 MiB at readback, so use this
path for a small acquisition check rather than an entire high-load run.
A digest is a consistency check, not a signature or independent capture
witness. Neither it nor a clean close proves durability, accepted service,
or a complete receive window.

## Linux-local receive-path shakedown

Before connecting any bench apparatus, exercise the file path on Linux with
an anonymous Unix-domain datagram socket pair. The command takes no network
address, sends exactly two messages inside the local process, and writes to
a new directory. It uses [Python's recvmsg](https://docs.python.org/3/library/socket.html#socket.socket.recvmsg)
and the kernel's [receive flags](https://man7.org/linux/man-pages/man2/recvmsg.2.html)
to distinguish a whole datagram from a truncated one.

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
python -m oma.pilot_local_shakedown "$scratch/bundle"
python -m oma.pilot_receipt_bundle_io "$scratch/bundle" \
  --capture local-shakedown --direction forward --epoch local-monotonic --stream-id 7
```

One message is a full 1472-octet pilot frame. The other is the same valid
prefix followed by an extra octet. The buffer returns identical bytes for
both, but only the intact message becomes a receipt. The report should show
two observations, one row, and one truncation. The row records 1448 useful
octets; the local timestamp bounds bracket the application read, not wire
arrival or the meter's time reference. This software check exercises a real
kernel API and file round trip, not any Ethernet port, PHY, throughput or
power. It does not qualify capture completeness or service.
