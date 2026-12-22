# Packet capture is not a receiver receipt

For an isolated Gigabit pilot, a packet capture is useful for locating where
traffic disappeared or checking whether a selected trace retained the complete
test payload. It does not independently prove delivery to the receiving
application. A mirrored-switch or host capture and the receiving process
observe different boundaries; a datagram may reach one but not the other.
Record the actual interface, link type, encapsulation, capture direction,
filter, timestamp source and window. Do not substitute captured bytes for
application-delivered bytes in the energy denominator.

## Check what was actually retained

The [libpcap savefile description](https://github.com/the-tcpdump-group/libpcap/blob/libpcap-1.10.5/pcap-savefile.manfile.in)
distinguishes retained record bytes from the reported original packet length.
A short snapshot may show the stream ID and sequence while omitting useful
payload or its trailing integrity bytes. Conversely, cutting non-UDP bytes
after the datagram can leave its entire payload intact. Validate the decoded
UDP extent separately. The check consumes already decoded offsets for the
declared unfragmented stream; it does not parse pcap files, assume a fixed
Ethernet offset in the lab, identify a flow, or reconstruct missing bytes.

For an invented untagged IPv4 example without IP options, a datagram starts
after 42 bytes of Ethernet, IP and UDP headers. The 1472-byte OMA1 datagram
includes a 20-byte header, 1448 useful bytes and 4 integrity bytes. A 96-byte
capture contains the sequence but cannot support a valid payload count; the
complete UDP extent needs at least 1514 retained bytes in this specific
example. Keep intact-byte evidence, a present sequence, and confirmed receiver
delivery as three distinct facts.

## Check coverage separately

The [libpcap statistics manual](https://github.com/the-tcpdump-group/libpcap/blob/libpcap-1.10.5/pcap_stats.3pcap)
notes that counters depend on the platform and where filters and buffering
are applied. A zero interface-drop counter may mean the statistic is not
implemented. An old savefile is not a replacement for live counter evidence.
Keep stats with the exact capture handle, time span and filter, and keep
missing/unsupported counters unknown. Even with supported zero counters,
check segment retention, clock scope and sender/receiver reconciliation
separately. Do not infer one-to-one capture or app coverage from snapshot
size, elapsed file timestamps, or counters alone.

## Recorder shutdown: input drain and output flush are separate

The [libpcap 1.10.5 break-loop manual](https://github.com/the-tcpdump-group/libpcap/blob/libpcap-1.10.5/pcap_breakloop.3pcap)
explains that capture interruption can leave an already-arrived batch
undelivered to the capture callbacks. An output
[flush](https://www.man7.org/linux/man-pages/man3/pcap_dump_flush.3pcap.html)
only writes data already passed to the dumper; it does not finish the
input drain or demonstrate durable storage.

For an optional recorder, verify its version and actual stop/drain path
in the rehearsal; keep the accepted cutoff independent of when buffered
records are written. In a synthetic control, IDs 100–103 entered before
the cut, but 103 did not reach the writer before a successful flush.
The retained file can be clean with zero reported drops and still miss
103. A drained control retains all four plus ID 104 exactly at the
exclusive cutoff; retain 104 in the raw trace but do not count it inside.
The fixture knows what reached the buffer; an offered sender ID alone
does not prove that fact in a real run. Unknown input drain or failed
final output means the trace cannot establish complete coverage, not
that the network lost those packets.

### Retain the type of statistics read

Direct Linux [PACKET_STATISTICS](https://man7.org/linux/man-pages/man7/packet.7.html)
reads reset that socket's counters. The
[pinned Linux libpcap backend](https://github.com/the-tcpdump-group/libpcap/blob/libpcap-1.10.5/pcap-linux.c#L1370-L1482)
accumulates those reads into per-handle results and can count packets
not yet delivered to the callback. In the same invented history, records
[9, 7, 0] from a reset-on-read source and [9, 16, 16] from a cumulative
source both mean seven drops after the first read. Do not use the last
zero or sum cumulative snapshots. Do not mix both readers on one socket.
This version updates the Linux interface-drop field from sysfs in the
promiscuous branch; a non-promiscuous zero is not independent evidence
that the interface saw no drops.

The offline helper in `oma.pcap_counter_history` requires the same
declared handle/epoch, statistic and exact time boundaries, plus
independent evidence excluding wraps, extra resets and unrecorded
consuming reads. It cannot derive those premises from the sample list
or certify the trace. See `tests/test_pcap_counter_history.py`.

No traffic was sent. The offline byte boundary tests are in
`tests/test_pilot_pcap_observation.py`.
