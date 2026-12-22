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

No traffic was sent. The offline byte boundary tests are in
`tests/test_pilot_pcap_observation.py`.
