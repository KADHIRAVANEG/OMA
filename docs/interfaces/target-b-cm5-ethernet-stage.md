# Target B first interface: CM5 UDP over a switched Gigabit uplink

**Status: proposed.** This is a finite first Target B interface, not a
motherboard bridge implementation. The existing [bridge requirements](../../hardware/motherboard/interfaces/bridge-contract.md)
retain the separate PCIe, DDR, accelerator, and storage research gates.
The 250 kbaud Target A UART prototype does not validate those interfaces
or this Gigabit Ethernet design.

## Exact boundary

Use two Raspberry Pi Compute Module 5 units on stock CM5IO carriers. Each
Pi terminates IPv4/UDP at a user-space datagram socket: the Raspberry Pi
Linux network stack drives the RP1 Gigabit MAC, the on-module Broadcom
BCM54210PE PHY, and the carrier's RJ45 magjack. Identify the actual NIC by
device path and MAC; do not require the interface name to be `eth0`.
The CM5 hardware and kernel documentation are design inputs, not evidence
that a specific unit negotiated a link. The internal RP1 connection is
not the routed experiment interface.

```text
CM5 A app ↔ Linux/RP1/PHY ↔ RJ45 ─ unchanged copper ─ switch A access
                                                      │
                       switch A SFP ═ uplink ═ switch B SFP
                                                      │
CM5 B app ↔ Linux/RP1/PHY ↔ RJ45 ─ unchanged copper ─ switch B access
```

The switches forward Ethernet frames; no IP routing, CPU/debug GPIO, PCIe
tunneling, memory transactions, or OMA POF adapter are in this path. The
fiber arm is 1000BASE-SX duplex multimode fiber with correct TX-to-RX
polarity. The copper arm is 1000BASE-T with copper SFPs in the same cages;
both 1 Gb/s full duplex. Switches, cage assignments, access cables, access
ports, host roles, and the rest of the switch configuration stay fixed.
Cisco C1200-16T-2G with two MGBT1 or two MGBSX1 modules is a candidate
stack, not a purchased or qualified configuration. Verify exact switch
model/firmware, supported hardware and module revisions, negotiation,
fiber type, minimum reach and receive-power limits before use. Native RJ45
uplink is a different comparison and cannot silently substitute. The
same-cage comparison still changes the transceiver and medium together.

Power the CM5 hosts separately, without PoE. If measuring energy for this
stage, meter both switches' AC inputs together and retain both switches'
module and supply costs. CM5 power is outside that measurement plane.
Record enclosure, thermal/fan condition, switch background settings and
config changes. A whole-assembly power experiment needs a separately
declared boundary for both variants; do not add vendor typical watts.

Separate the normal-power and recovery-boot source qualification using the
[CM5 power and recovery readiness note](CM5-POWER-RECOVERY.md).
The [CM5 thermal and host-service boundary](CM5-THERMAL-BOUNDARY.md)
adds the cooling/host diagnostic requirements and their limits.

## One controlled service profile

- Isolated, untagged test segment with no default route on the test NICs;
  for example 192.0.2.1/30 and 192.0.2.2/30 on this private segment only
  ([RFC 5737](https://www.rfc-editor.org/rfc/rfc5737)). Record NIC-to-port
  mapping and verify the peer uses the wired test interface. Control/log
  traffic remains on a separate interface or local console; warm ARP before
  accepted windows and avoid changing offloads system-wide.
- Use one connected IPv4 UDP socket on each host, bound to its own
  test-interface address and port 46000. Both sockets send and receive
  simultaneously with distinct OMA1 stream IDs bound to direction and
  capture epoch. OMA1 is the existing experimental envelope, not a
  production transport: 20-byte header, 4-byte CRC, up to 1448 useful bytes.
  Accept only known stream, sequence, full datagram, and verified payload.
  Check the 1500-byte path MTU; reject fragmentation or ambiguous aggregate
  boundaries. Keep successful-send evidence, unique receiver receipts,
  duplicates, truncation, refusal and missing/unknown coverage separate.
- One initial **planning** offer point is 10,000 datagrams/s per direction
  with 1448 useful bytes each. That is 115.84 Mb/s offered useful payload
  and about 123.04 Mb/s nominal wire load in each direction (1538 byte-times
  per datagram, including preamble and gap). Start below this if storage,
  meter or host preparation is incomplete. Fix direction-specific pacing
  and tolerance before opening the comparative window; no catch-up bursts
  or in-window retries. No assumption that offered and delivered rates
  match. Check [the existing Ethernet planner](../research/pilot-ethernet-ceiling.md)
  and [storage budget](../research/pilot-capture-storage.md) before choosing
  durations. At this rate a 600 s duplex arm would contain 12 million
  datagrams, or 17.664 GB of UDP bytes before logs/hex encoding.
- UDP itself has no flow control, retransmission, or delivery guarantee.
  Restrict this non-adaptive pacing to the controlled isolated bench, not
  a production endpoint. Record operational EEE and Ethernet PAUSE per
  applicable hop; use one fixed compatible configuration within a comparison
  and never interpret PAUSE counters as application backpressure time.
  Receive buffer overflow, truncation, bad payload, missing receipt and
  loss after a link event are different conditions. Do not infer PHY BER
  from any single software counter or from zero observed missing packets.
- Recovery is deliberately fail-and-rerun: link-down, renegotiation,
  changed endpoint/clock epoch, or collector/storage fault quarantines
  the whole comparison window and retains its rejected row. Stop the
  workload; verify correct cable/module plus 1 Gb/s full duplex at both
  uplink ends and both CM5-facing links; rewarm, perform the predetermined
  settle check, and use fresh capture and stream IDs in a prespecified
  replacement slot if allowed. A stale datagram cannot qualify the new
  stream. UDP restoration after an operator reset is not proof of
  transparent device recovery or a recovery-time guarantee.

## Independent gates and next software step

| Gate | Required acceptance evidence | Claim it may support |
|---|---|---|
| B0, socket semantics | Connected IPv4 sockets with local positive and wrong-stream/truncation negative controls; closed raw capture independently decoded and matched to exact offered payload | OMA1 socket/normalization behavior for this software environment only |
| B1, same-medium bench | Freeze stock CM5/CM5IO and switch profiles; verify cages, rates, directions, polarity, optical operating window (for fiber), complete application receipts, independent same-medium reconnect and recovery control, meter resolution and clock evidence | Feasible workload and repeatable measurement method on the named setup, not an energy advantage |
| B2, paired trial | B1 qualified for both arms; matched directional delivered useful bit rates with a predeclared tolerance and integrity/coverage criterion; registered actual half-open AC and service windows, both-switch energy, fixed block roster with misses retained, bounded uncertainty and useful effect threshold | Comparative AC energy per delivered useful bit at the named Gigabit settings only |
| B3, board integration | Actual optical-engine or carrier design, electrical host interface, signal integrity, optical margin/variation, thermal/rail evidence, reset and independent validation of the claimed function | Only the implemented and measured board function; cannot transfer B2 to PCIe, DDR, coherence or the 32 Gb/s model |

For B0, the next acquisition change is to use the same frozen schedule and
raw writer from the [independent Unix-socket rehearsal](../research/pilot-local-independent-acquisition.md)
but swap only the adapter for two IPv4 UDP sockets. Verify `recvmsg` length,
`MSG_TRUNC` and expected peer, then feed existing
[OMA1 raw receipt replay](../research/pilot-raw-receipts.md). Confirm late and
would-block decisions are retained; maintain separate receiver coverage.
Use loopback first, not a public network. Run B1 only after authorization
and actual test equipment are available. On B2, compose the
[timed roster audit](../research/pilot-timed-roster.md),
[physical path identity](../research/pilot-physical-path.md),
and use the paired energy calculation. Do not let a time check hide a missing
calibration or complete source. No stage advances on vendor specifications
alone; no hardware was tested for this design.

## Primary references

- Raspberry Pi [CM5 datasheet, Ethernet section](https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-8-cm5-datasheet.pdf#page=8),
  [CM5IO datasheet, Ethernet section](https://pip-assets.raspberrypi.com/categories/1097-raspberry-pi-compute-module-5-io-board/documents/RP-008182-DS/cm5io-datasheet.pdf#page=7),
  and [RP1 controller documentation](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/computers/io-controllers/rp1.adoc).
- Cisco [Catalyst 1200 series data sheet](https://www.cisco.com/c/en/us/products/collateral/switches/catalyst-1200-series-switches/nb-06-cat1200-ser-data-sheet-cte-en.html)
  and [Catalyst 1200/1300 switch transceiver documentation](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/Administration-Guide/catalyst-1200-admin-guide/status-and-statistics.html).
- IETF [UDP usage guidelines, RFC 8085](https://www.rfc-editor.org/rfc/rfc8085)
  and [Linux UDP API](https://man7.org/linux/man-pages/man7/udp.7.html).

## B0 first socket and file-replay control (Linux development host)

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
python -m oma.target_b_loopback "$scratch/rehearsal"
python -m oma.target_b_loopback --replay "$scratch/rehearsal"
pytest -q tests/test_target_b_loopback.py
```

The fixed roster creates only two mutually connected IPv4 UDP endpoints on
127.0.0.1 with ephemeral ports and bounded read timeouts. This is not the
scheduled B0 acquisition yet. Four admitted datagrams (two each direction)
are generated from the existing deterministic OMA1 payload, with two
separate negative controls: a complete old-stream datagram and a full
datagram copied into a buffer four octets too short. The latter must report
`MSG_TRUNC`; its excluded copied prefix is not promoted into the raw
application-datagram CSV. The old stream is preserved under a distinct
probe scope, rejected under the current stream identity, and independently
replayed against its original expected identifier and payload.

Observed on the Linux development host: each direction retained two exact
1448-byte useful payloads (2896 useful octets per direction); the old
stream retained one exact datagram under its own probe scope but added zero
current-stream octets; one truncation was recorded with zero admitted
rows and octets. Each closed bundle's original raw bytes and SHA-256
manifest were independently reopened through the existing normalization
and replay helper, yielding the identical summary. The manifest's
truncation count records the local adapter's report, not an independent
kernel trace, and file agreement cannot authenticate capture provenance.
The tests also reject modified retained bytes and swapped scope bundles.
No acquisition coverage, pacing, throughput or physical link qualification
is claimed. The fixed-count local read timestamps are not wire arrival
times; no CM5, Ethernet NIC, power meter or fiber was involved.

## B0 independent scheduled IPv4 offers and retained receipts

The same bounded scheduler and raw writer used for anonymous Unix datagram
rehearsals now also accept an explicit IPv4-loopback mode. This is a
development-host application control, not a CM5 or wire experiment. The
IPv4 mode connects exactly two ephemeral UDP sockets on 127.0.0.1, checks
their mutual peer identity on reads, and requests an 8192-byte receive
buffer on each. The effective buffer size is read back from the kernel,
not assumed to be datagram capacity. The receiver may start late on
purpose; the sender follows the independently specified schedule rather
than waiting for a receipt. The local scope identifier differs from that
of the Unix-domain experiment.

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
for pause in 0 200000; do
  python -m oma.pilot_local_independent "$scratch/run-$pause" \
    --count 200 --size 1448 --period-us 1000 --tolerance-us 900 \
    --pause-us "$pause" --ipv4-loopback
  python -m oma.pilot_local_independent_replay "$scratch/run-$pause" \
    --count 200 --size 1448 --period-us 1000 --tolerance-us 900 \
    --pause-us "$pause" --ipv4-loopback
done
```

Example actual Linux software runs, independently reopened from closed
raw files (200 planned offers per direction; values depend on scheduling
and queue conditions). Both actual receive buffers reported 16384 bytes.
No would-block outcomes occurred in these two runs.

| Initial read-loop delay (us) | Direction | Planned | Send returned | Skipped late | Exact retained | Returned without exact receipt |
|---:|---|---:|---:|---:|---:|---:|
| 930 | Forward | 200 | 175 | 25 | 175 | 0 |
| 930 | Reverse | 200 | 172 | 28 | 172 | 0 |
| 200219 | Forward | 200 | 194 | 6 | 7 | 187 |
| 200219 | Reverse | 200 | 193 | 7 | 7 | 186 |

The paused receiver is a negative control: a successful socket send
does not assert a delivered payload. Seven exact receipts are 81088
useful bits in each direction, not 194 or 193 successful deliveries.
The count of returned sends without retained exact receipts is not a
kernel drop counter: an unobserved packet, a dropped datagram and lost
capture evidence cannot be distinguished by these files. The replay
requires the externally declared transport mode, the full ordered sender
decision roster, exact retained payload and stream identity, consistent
read-call brackets and writer counts. It rejects cross-transport scope
substitution, unreconciled writer exclusions and altered file hashes.
Even a coherent rehashed empty receipt file cannot establish coverage.
The report deliberately leaves capture completeness and service
qualification false; the scheduler's collection flag applies to sender
attempt evidence only. Neither example demonstrates the complete
intended schedule.

See the [Linux UDP API](https://man7.org/linux/man-pages/man7/udp.7.html)
and [socket buffer semantics](https://man7.org/linux/man-pages/man7/socket.7.html)
for the transport distinction and effective buffer reporting. Use
physical path evidence separately: two non-loopback IP addresses on the
same network namespace can still be joined by a local route. A successful
exchange or an expected peer address alone does not identify a wire.
A separate disposable namespace check could not open the netlink socket
on the development host; no virtual Ethernet traversal was established.
No host network configuration was changed, and no packets were directed
to the public network. B1/B2 remain open.

### Distinguish missing application receipts from socket drops

An optional `--rxq-overflow` mode makes the kernel's per-socket receive
queue counter independently visible during the IPv4 rehearsal. Linux
`SO_RXQ_OVFL` is a cumulative uint32 drop count attached to a received
datagram as ancillary data ([socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html)).
The option is enabled before offers begin on fresh, private connected
sockets. On x86-64 and 64-bit AArch64 Linux (the intended CM5 host
architecture), if Python omits the constant, use UAPI option 40.
The [Linux v6.12 generic header](https://github.com/torvalds/linux/blob/v6.12/include/uapi/asm-generic/socket.h)
defines that value; its [mandatory header list](https://github.com/torvalds/linux/blob/v6.12/include/uapi/asm-generic/Kbuild)
and [wrapper generation](https://github.com/torvalds/linux/blob/v6.12/scripts/Makefile.asm-headers)
select the generic header for ARM64, which has no socket.h override.
The [Raspberry Pi 6.12 kernel source](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/include/uapi/asm-generic/socket.h)
was independently checked to use the same definition and fallback.
Other ABIs without the Python constant are refused, including a
32-bit process reporting aarch64. This is a source-backed selection,
not a live ARM64 result. The actual installed CM5 kernel and Python
must still accept the option and produce valid ancillary data in an
isolated rehearsal; the current native replay is x86-64 only.

A receiver which drains datagrams already queued before overflow may
never see a counter in those reads. After the sender has stopped, the
collector has drained, and the scheduled window has ended, send one
distinct direction-specific marker through each same socket pair.
Read exactly that marker and its ancillary data with bounded timeout.
This control is not in the offered roster or useful-bit denominator.
Refuse unexpected, duplicate or truncated ancillary messages; preserve
the observed uint32 bytes and byte order, marker bytes and read-call
time bracket separately in the report. The two marker reads are serial
in forward then reverse order. Replay rejects reverse chronology or
more than one microsecond of apparent overlap; one microsecond may
arise from flooring starts and ceiling ends. A constructed report with
valid marker bytes and individual post-window bounds can otherwise
misrepresent that order. This is a necessary timing-consistency check,
not authenticated capture. Absence of the counter remains
unknown, not a measured zero. Replay refuses a counter larger than the
number of returned sends without exact receipts. A smaller count does
not make the residual a physical-link loss. Counter agreement is an
aggregate local diagnostic, not individual missing-record attribution
or authenticated capture provenance.

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
for pause in 0 400000; do
  python -m oma.pilot_local_independent "$scratch/run-$pause" \
    --count 100 --size 1448 --period-us 4000 --tolerance-us 3500 \
    --pause-us "$pause" --ipv4-loopback --rxq-overflow
  python -m oma.pilot_local_independent_replay "$scratch/run-$pause" \
    --count 100 --size 1448 --period-us 4000 --tolerance-us 3500 \
    --pause-us "$pause" --ipv4-loopback --rxq-overflow
done
```

Actual example on the x86-64 Linux development host (100 planned offers
per direction; no would-block outcomes). Counts are variable with host
scheduling; both arms missed scheduled offers. Each paused-run socket
counter accounts numerically for its returned-but-not-retained count.

| Initial read-loop delay (us) | Direction | Returned | Skipped | Exact retained | Missing after send return | Socket drop counter |
|---:|---|---:|---:|---:|---:|---:|
| 9119 | Forward | 85 | 15 | 85 | 0 | Absent |
| 9119 | Reverse | 81 | 19 | 81 | 0 | Absent |
| 400201 | Forward | 97 | 3 | 7 | 90 | 90 |
| 400201 | Reverse | 96 | 4 | 7 | 89 | 89 |

The final probe is not a packet capture, port counter, physical error
counter or measurement of a cable. The collector does not treat the
unpaused arm's absent counters as zero. The two paused counts are
local-socket evidence in this controlled example, not an estimator of
optical or copper BER, physical throughput or energy. Both runs remain
false for acquisition completeness and service qualification.
