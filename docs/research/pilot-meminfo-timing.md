# One socket counter, two observation times

This separate B0 loopback control explains why an old queued payload
may have no drop ancillary data despite later loss on the local socket.
It is neither a second independent loss instrument nor an amendment to
the existing [fixed-rate queue rehearsal](pilot-ipv4-rxq-repeatability.md),
its archived outputs, or the high-rate optical model.

## Source boundary

Linux v6.12 [generic socket UAPI](https://github.com/torvalds/linux/blob/v6.12/include/uapi/asm-generic/socket.h)
defines SO_MEMINFO (55); [the layout](https://github.com/torvalds/linux/blob/v6.12/include/uapi/linux/sock_diag.h)
lists nine uint32 fields, with SK_MEMINFO_DROPS at zero-based index 8.
[Socket implementation](https://github.com/torvalds/linux/blob/v6.12/net/core/sock.c)
reads the live sk_drops value. The Raspberry Pi
[6.12 implementation](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/net/core/sock.c)
uses the same field. Separately, the
[UDP receive enqueue path](https://github.com/torvalds/linux/blob/v6.12/net/ipv4/udp.c)
stores a copy of that counter in the accepted buffer via
[sock_skb_set_dropcount](https://github.com/torvalds/linux/blob/v6.12/include/net/sock.h);
the [ancillary generator](https://github.com/torvalds/linux/blob/v6.12/net/socket.c)
only attaches a nonzero saved value when enabled. Thus the two
observations need not agree when the queued packet predates drops.

The installed x86-64 Linux headers agreed with the pinned UAPI values.
The standalone script requests one extra word so an unexpected extended
returned layout is not silently decoded as the checked nine-word layout.
It rejects malformed/unsupported results; it does not infer support on
an untested architecture from the value alone. The same option may
be source-supported on 64-bit AArch64, but the CM5 was not run.

## Bounded local acquisition

On a fresh pair of connected IPv4 datagram sockets restricted to
127.0.0.1, enable SO_RXQ_OVFL on the receiver before any offer,
request an 8192-byte receive buffer, and record the kernel-reported
buffer setting. Read SO_MEMINFO before offers, then either send a
single record or a bounded burst of 100 records (each exactly 1448
bytes, with a unique uint32 ID followed by a fixed payload).
The receiver does not read during the burst. Snapshot once these
send calls return, drain queued data until a nonblocking read finds
none, snapshot again, then send and receive one exact separate marker
and snapshot a final time. Each snapshot retains the raw bytes,
native byte order and monotonic call bracket. IDs and payload bytes
are checked; the ancillary count remains null if absent.

The marker is not an offer or useful payload in the denominator;
on failure or unsupported diagnostics, withhold the control rather
than replacing the required marker with a live snapshot. This
one-way burst is not a fixed-rate or duplex link benchmark. No external
IP, device, socket configuration outside the fresh private sockets,
instrument or non-loopback interface is used.

## Actual observations (Dec 27, 2026, IST)

The [retained JSON](pilot-meminfo-timing-observed.json) contains the
four standalone runs acquired on Linux 6.18.64, x86_64. All reported
receive-buffer settings were 16384 bytes. This value is a setting,
not the number of useful bytes the queue can hold.

| Run | Returned sends | Exact retained records | Queued records with ancillary present | Live drops before / burst / drain / marker | Fresh marker count | Missing exact receipts |
| ---: | ---: | ---: | ---: | --- | --- | ---: |
| 1 | 1 | 1 | 0 | 0 / 0 / 0 / 0 | absent | 0 |
| 2 | 100 | 7 | 0 | 0 / 93 / 93 / 93 | 93 | 93 |
| 3 | 100 | 7 | 0 | 0 / 93 / 93 / 93 | 93 | 93 |
| 4 | 100 | 7 | 0 | 0 / 93 / 93 / 93 | 93 | 93 |

In each burst the seven returned records are IDs 0 through 6.
Their individual drop messages are absent although the snapshot
already records 93 drops before reading them; the later exact
marker carries 93. The single-send run shows live zero and absence,
not an inferred zero ancillary value. Both observations of 93
are from the same socket's cumulative counters, not independent
measurements. The exact receipts establish which local records
were retained; the counter cannot identify a particular dropped
record or reveal all possible causes. The three repeated outcomes
do not establish a general queue capacity or confidence bound.

Re-execute the separate control on a compatible private Linux host:

```sh
export PYTHONPATH=src
for n in 1 100 100 100; do
    python -m oma.target_b_meminfo --count "$n"
done
```

Timing, count and hash may differ with a new host or run. The retained
JSON SHA-256 is
`6cd88ead0f1b884d51d950be720bfe4ea2d82063da0360d426fd8d0128174107`.
Tests cover the checked layout, short/long results, ABI fallback,
refusal of unbounded plans and live local control. Even a reconciled
diagnostic is not a service qualification or physical validation.
The existing receiver marker contract, matched-link benchmark,
optical BER and energy boundaries remain unchanged.
