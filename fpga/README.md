# Portable PRBS verification logic

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
`rtl/oma_prbs7.v` contains a synchronous enabled generator and aligned checker.
Reset seeds the LFSR to 1, clears 64-bit evaluated-bit/32-bit error counters and
sticky overflow. Input is sampled only when valid; it must already be synchronous.
No clock recovery or automatic PRBS alignment is provided. Reset/alignment must be
coordinated by a future controller. Counts saturate; overflow invalidates continued
BER statistics. Nominal storage is about 111 flip-flops, not a placed resource report.

```sh
iverilog -g2012 -s tb_prbs7 -o /tmp/oma-prbs.vvp rtl/oma_prbs7.v testbench/tb_prbs7.v
vvp /tmp/oma-prbs.vvp
```

The aligned loopback checks the state period, matching shift-register order,
two errors in 1000 valid samples, pauses, reset and saturation. Its reference
uses the same shift transition as the RTL, and transmitter enable shares
receiver valid. A separately driven phase witness therefore complements it.

## Independent receiver phase control

```sh
iverilog -g2012 -s tb_prbs7_phase -o /tmp/oma-prbs-phase.vvp rtl/oma_prbs7.v testbench/tb_prbs7_phase.v
vvp /tmp/oma-prbs-phase.vvp
```

The frozen output vector in the new testbench comes from a scalar sequence:
begin with the seven observed bits 0000001, then append the XOR of the bits
seven and six places earlier. The scalar reference can be reproduced without
instantiating the RTL generator or checker:

```python
b = [0, 0, 0, 0, 0, 0, 1]
while len(b) < 254:
    b.append(b[-7] ^ b[-6])
assert b[:127] == b[127:]
assert sum(b[:127]) == 64
print("".join(map(str, b[:127])))
for k in range(127):
    mismatches = sum(a != c for a, c in zip(b[:127], b[k : k + 127]))
    assert mismatches == (0 if k == 0 else 64)
```

| Controlled input | Evaluated valid bits | Mismatches |
|---|---:|---:|
| Two aligned periods with both sides paused | 254 | 0 |
| Aligned initial phase | 127 | 0 |
| Each of 126 nonzero circular offsets (separate resets) | 127 | 64 |
| Aligned with one substituted bit | 127 | 1 |
| 37 aligned bits, one omitted-valid source bit, 127 following valid bits | 164 | 64 |

The omission is deliberately excluded from evaluated_bits because valid is
low. The receiver retains its previous expectation, while the stimulus source
advances by one bit. The same checker counts cannot establish the cause of the
64 mismatches: an alignment slip is not 64 independently corrupted physical
bits. This control does not implement phase recovery, clock recovery, a
serial transceiver, a bit-loss detector, or a physical BER measurement.
No FPGA was programmed or tested.
