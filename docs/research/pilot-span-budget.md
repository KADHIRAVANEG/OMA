# Optional Gigabit pilot: budget mirror traffic at the analyzer port

A bidirectional workload uses two independent transmission directions on the
test link. Copying both directions onto a single monitor port sends both copies
in **one** transmission direction. A full-duplex 1 Gb/s analyzer connection
doesn't supply 2 Gb/s from switch to analyzer.

The [Catalyst 1200 administration guide, SPAN section](https://www.cisco.com/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/Administration-Guide/catalyst-1200-admin-guide/status-and-statistics.html#span)
describes Rx and Tx copies sharing a destination. It also warns that copies
may be lost when the destination cannot keep up, and that an ingress copy can
include a frame the switch later discards. These are properties of the
diagnostic path, not evidence of application delivery.

## Screen the proposed configuration, not the physical link

For the illustrative maximum-size OMA1 packet, count 1448 useful octets and
24 application overhead octets. An untagged Ethernet II analyzer output with
a 20-octet IPv4 header uses 1538 octet-times per packet when FCS, preamble
and interframe gap are included. Use the **analyzer egress** frame format;
do not reuse this value if that output changes encapsulation.

Multiply each selected stream's **offered** useful rate by 1538/1448 to
obtain ideal continuous wire demand, then sum the selected copies. Supply
separate allowance for competing traffic when applicable. For a 1 Gb/s
analyzer egress:

| Selected copies (useful Mb/s) | Ideal egress demand (Mb/s) | Capacity screen |
| --- | ---: | --- |
| 800, one direction only | 849.724 | Below capacity before any reserve |
| 800 + 100, both directions | 955.939 | Below capacity; exceeds budget with 50 Mb/s reserved |
| 800 + 800, both directions | 1699.448 | Exceeds capacity even without other traffic |

The ideal symmetric ceiling with no competing traffic is about **470.741 Mb/s
useful in each direction**. Equality leaves no headroom. This is a
steady-stream capacity check, not a buffer model or a finite-window loss
estimate. Below capacity, short simultaneous bursts can still overwhelm
the destination or the capture host. Above capacity, do not plan on retaining
every offered copy continuously. Neither case says how many packets the switch
or analyzer actually lost.

Reproduce the screen offline with the existing [Ethernet service
arithmetic](pilot-ethernet-ceiling.md):

```sh
PYTHONPATH=src python -m pytest -q tests/test_pilot_span_budget.py
```

When planning the copper/fiber comparison, keep the receiving applications'
independent full-window evidence in both directions. Do not lower just one
leg's workload to fit the monitor. A scoped trace may help diagnose a
rehearsal, but it cannot substitute for that evidence or establish a loss rate,
energy result or bench qualification. No switch, mirror or analyzer was tested.
