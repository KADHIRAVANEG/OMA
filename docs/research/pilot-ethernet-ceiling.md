# Screen Ethernet traffic plans before collecting pilot data

This models ideal UDP traffic over full-duplex Ethernet II. It does not run
a sender or provide evidence of achieved throughput, latency, errors or
energy. Enter the nominal **MAC** rate, not the electrical or optical
signaling rate. The model uses one unfragmented IPv4 datagram per frame,
at most one VLAN tag and a 1500-octet IP MTU. It excludes IPv6, jumbo frames,
fragmentation, encapsulation, half-duplex Ethernet, and device-specific
pacing, gap variation or overhead.

The wire cost includes destination and source addresses, EtherType, IPv4
and UDP headers, padding to the minimum 64-octet MAC frame, FCS, preamble,
start delimiter and a nominal 12-octet-time interframe gap. The gap counts
against continuous traffic but is not part of the MAC frame. This follows
the frame accounting shown in the [IEEE working-group material](https://www.ieee802.org/3/by/public/May15/sun_3by_01_0515.pdf),
IPv4 [RFC 791](https://www.rfc-editor.org/rfc/rfc791), IP over Ethernet
[RFC 894](https://www.rfc-editor.org/rfc/rfc894) and UDP
[RFC 768](https://www.rfc-editor.org/rfc/rfc768). If a sequence header
occupies UDP payload but is not useful to the application, exclude its bits
from the denominator, not the wire cost. Use the same definition at both ends.

## Directional preflight

```sh
PYTHONPATH=src python -m oma.ethernet_service_io \
  docs/research/fixtures/pilot-ethernet-directional-synthetic.json
```

With 64 useful octets per datagram, the ideal sustained ceiling at 1 Gb/s
is about **492.308 Mb/s** in each direction. A forward target of 500 Mb/s
requires 1,015,625,000 wire bits per second and exceeds the ideal budget.
The 400 Mb/s reverse target uses 812,500,000 wire bits per second; the
illustrative 20 Mb/s reserve leaves 167,500,000. Keep forward and reverse
budgets separate, but sum streams that share a direction. Equality leaves
no reserve; positive slack alone does not establish that hardware or a host
can deliver the requested service. A short mixed burst can violate a
deadline even if the long-term offered rate fits the link.

The finite-window helper counts only complete serializations whose preamble
through FCS fit inside the window, and does not charge a trailing interframe
gap. This is not an upper bound on arbitrary receiver timestamp counts
when a frame can straddle the observed boundary. These fixture rates are
planning examples, not hardware results or validation of the 32 Gb/s model.

For evidence of pacing rather than ideal serialization feasibility, use
the separate [sender burst screen](pilot-sender-burst.md).
