# Distinguish UDP datagrams from receive observations

For the first Gigabit shakedown, record both tools' versions and arguments,
declare the observation layer, and leave iperf3's UDP GSO/GRO opt-in out unless
the test explicitly needs it. Verify the effective socket setup; avoid global
NIC changes for this check. [Pinned ESnet iperf3 option handling](https://github.com/esnet/iperf/blob/3.22.2/src/iperf_api.c#L1740-L1746)
enables both directions of that feature when requested but does not prove
that both endpoints support it. This is not a finding against iperf3's
reporting.

- [Linux UDP](https://www.man7.org/linux/man-pages/man7/udp.7.html) explains
  why one send may represent multiple logical datagrams and why a receive
  buffer may carry one or several with a segment stride. Even without GRO,
  [recvmmsg](https://man7.org/linux/man-pages/man2/recvmmsg.2.html) can return
  several logical messages in one system call.
- [recvmsg](https://www.man7.org/linux/man-pages/man2/recvmsg.2.html) distinguishes
  payload and control truncation. Preserve both flags, actual copied length,
  reported length, stride provenance and the decoded per-segment identities.
  A complete aggregate can have a short final segment; a truncated copy can
  imitate it. Length cannot recover a missing identity or copied bytes.
- Freeze the socket/capture/flow/direction and offered lengths for a single
  test stream. Record exact same-window support before using admitted bytes
  in the energy denominator. The optional replay consumes declared identities,
  not raw packets; it does not verify their decode or complete acquisition.
  This small IPv4 test profile supports positive useful payload and caps an
  aggregate at 64 pieces by policy, not as a claim about all receive stacks.

```sh
PYTHONPATH=src python -m oma.pilot_datagram_io docs/research/pilot-datagram-synthetic.json
```

The invented 160-byte complete observation holds three 64/64/32-byte
datagrams. Their 8-byte application headers leave 136 unique useful bytes;
another receipt for the same sequence adds no unique payload. A reported
160-byte message with 96 bytes copied is withheld, not counted as loss or
silence. Good rows remain useful evidence, but full collection is unresolved.
Neither a read timestamp nor any reconstructed identity is evidence of
independent per-packet arrival times, wire pacing or PHY bit errors. Keep the
existing receipt and timing qualification independent. No live traffic or
hardware was used.
