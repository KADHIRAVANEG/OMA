# Independent Target A single-octet insertion replay

The earlier dropped-byte controls do not establish recovery after an extra
octet enters the Target A byte stream. The native insertion sweep uses a
separate bitwise CRC and seven-stage PRBS reference encoder, checks its
74-byte frames against the production encoder, then inserts a single
octet at each of the 75 cuts around the second of four consecutive frames.
The first and both following intact frames must advance the delivery
cursor exactly once at their last octet, not merely contribute to an
aggregate count. A separate byte-window oracle checks whether either of the
two 74-octet windows of the 75-octet modified frame exactly equals the
original middle frame. Its prediction determines whether the middle must
qualify or exactly one gap is expected. Its cursor must match the next
expected sequence. The final
cursor, reorder count and pending parser bytes must also reconcile.

| Independent stream group | Cases | Four qualified frames | Three qualified frames | Failed controls |
|---|---:|---:|---:|---:|
| Starts 0 through 255; inserted 00, aa, 55, ff | 76800 | 2312 | 74488 | 0 |
| Four starts 0000fffe, 00fffffe, 7ffffffe, fffffffe; all 256 inserted values | 76800 | 2056 | 74744 | 0 |

The boundary group crosses sequence-byte carries, the uint32 half-range
and sequence wrap. A four-frame outcome does not mean the inserted
octet was detected: an extra octet can be ignored or leave a valid
candidate unchanged. A three-frame outcome is one missing delivery in a
deliberately constructed stream, not a measured optical error or PHY BER.
The finite grid is not exhaustive over all uint32 sequences, insertions,
multiple faults, timing, or device states.

Run from the repository root (the portable workflow runs this exact
native control in addition to the existing firmware checks):

```sh
cc -O2 -std=c11 -Wall -Wextra -Werror -fsanitize=undefined -Ifirmware/include \
  firmware/src/oma_protocol.c firmware/tests/insertion_sweep.c -o /tmp/oma-insertion-sweep
/tmp/oma-insertion-sweep
```

No firmware behavior, wire format, hardware evidence or matched-link
simulation changed. Target A is separate from OMA Link P1; these results
do not compare the protocols' rates or physical reliability.
