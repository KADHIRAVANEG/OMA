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

The testbench checks period 127, independent reference ordering, two errors in
1000 valid samples, pauses, reset and saturation. No FPGA was programmed or tested.
