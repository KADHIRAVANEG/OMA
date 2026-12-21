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
