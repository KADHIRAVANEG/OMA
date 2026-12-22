# Use iperf3 UDP summaries for shakedown, not for unique delivery

For the first Gigabit switch trial, use iperf3 UDP to check offered load and
spot throughput, loss and pacing symptoms. Do not use its summary alone as the
number of unique useful bits delivered in each accepted meter window. This is
a boundary of the summary, not a claim that iperf3 is unsuitable as a traffic
tool or that duplication occurred in OMA.

## What the pinned source counts

In [ESnet iperf3 3.22.2's receive path](https://github.com/esnet/iperf/blob/3.22.2/src/iperf_udp.c#L112-L207),
the byte counter includes datagram bytes received in the running state before the
sequence classification. The sequence tracker remembers the largest received
sequence number. A forward gap increments estimated loss. A nonadvancing
arrival counts as out of order and may decrement that estimate without a
record of whether this exact sequence has already been seen. The test header
uses 12 or 16 octets for timestamps and the sequence counter, depending on
counter width. Do not count header octets as useful test payload when that is
the declared application boundary.

Keep sender, receiver, and reverse-direction totals distinct; the
[reporting implementation](https://github.com/esnet/iperf/blob/3.22.2/src/iperf_api.c#L4599-L4691)
uses different fields and intervals for different directions. A sender count
can expose a possible trailing gap not visible from the receiver high-water
mark alone. It cannot tell a recovered packet from a duplicate.

## Invented counterexample

One stream is declared to offer IDs 1–4. Three full 1200-octet datagrams arrive
in both cases, each including a 16-octet test header. Both cases have receiver
high-water mark 3, estimated missing count 0 and one nonadvancing arrival.
This compares selected counters, not all report fields such as jitter.

| Receiver arrivals | Datagram octets counted | Unique useful bits | Sender IDs not delivered |
| --- | ---: | ---: | --- |
| 1, 3, 2 | 3600 | 28,416 | 4 |
| 1, 3, 1 | 3600 | 18,944 | 2, 4 |

The lower sequence is a genuine late delivery in the first row and a duplicate
in the second. Assuming every arrival counts as useful would overstate the
second row by 50% even after removing the test headers. Sending no packet
to a real interface, the offline test replays this distinction:

```sh
python -m pytest -q tests/test_iperf_udp_evidence.py
```

For an energy ranking, independently capture sequence-level evidence over
the full accepted window in each direction, and bind it to the declared
sender range, receive scope, and meter times. If a recorder rotates, use one
deduplication scope across all segments, not a sum of intermediate totals;
prove coverage separately. If those conditions are unavailable, treat the
run as shakedown and withhold energy-per-useful-bit ranking. No actual switch,
bench power, wire-rate or packet-loss results are reported here.
