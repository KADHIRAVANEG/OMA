# Target A endpoint firmware — Designed / host-tested, not hardware-tested

Original source, © 2026 Kadhiravan EG. All Rights Reserved.
Selected purchased endpoint: Arduino Mega 2560 Rev3 A000067, ATmega2560, 16 MHz.
USART1 maps to D18/TX1 and D19/RX1 in the official board pinout; J2 mapping is in
`docs/interfaces/prototype-uart.md`. USB diagnostics use USART0; no MCU pinout is
invented. Standard endpoint oscillator/reset/programming circuitry is retained.

```sh
make -C firmware test
make -C firmware avr  # avr-gcc, avr-objcopy and avr-size on PATH
```

Build results are local in `build/`. Do not flash or connect unreviewed hardware.
Use the purchased board's official bootloader/programming procedure and verify
board identity/clock. No programming command is automatically executed.

Wire format at 250000 baud 8N1 (74 bytes): AA 55, little-endian sequence uint32,
big-endian CRC16 of the first six header bytes, 64 PRBS payload bytes, big-endian
payload CRC16. CRC is CCITT-FALSE (poly 0x1021, initial 0xffff, no reflection/XOR).
PRBS polynomial x^7+x^6+1, output MSB before shift, seed = sequence%127+1.
Both peers independently transmit the same deterministic test sequence; this is
not a transaction or commercial protocol. No retransmission conceals errors.

Traffic starts after a 500-ms power settling delay. A receive ring captures UART1
in an interrupt; the main loop checks frames and sends generated traffic. USART0
diagnostics are 115200 baud 8N1 (nominal requested host setting; AVR divider gives
117647 baud at exactly 16 MHz, +2.12%; scope/bridge compatibility must be checked).
Commands `p`, `s`, `r` pause TX, start TX and reset receive diagnostic counters.
Counters are reported once/second with `ms`, `frames`, `good`, `bits`, `errors`,
`gaps`, `reorder`, `crc`, `hdr`, `uart`, `overrun`, `up`. `bits` and `errors` are high32:low32
unsigned pairs: combine as high*2^32+low. `up` means a framed receive within 100 ms;
it is not an error-free quality certification. Reset receive counters does not
reset the running TX sequence. Counter rollover must be considered for long runs.

Goodput = delta(good)*512 / elapsed seconds from endpoint ms, with a separately
calibrated time reference and aligned sender/receiver observation windows; the
`r` command alone does not synchronize a measurement window. `good` counts
CRC-clean, error-free frames accepted at or ahead of the next sequence number.
The first complete, header-valid frame establishes the sequence baseline; after
that, a modular forward distance below half the 32-bit sequence space advances
the cursor. `gaps` counts skipped sequence positions. Late and duplicate frames
increment `reorder`, never move the cursor backward, and do not count toward
goodput or fill prior gaps. A frame exactly half the sequence space ahead is
treated as out of order. This is a conservative accepted-forward count, not
general reordering or duplicate tracking. Use sender counts to verify window
boundaries, including losses before the first or after the last received frame.

UART framing/parity/overrun, discarded headers, sequence loss/reorder and
CRC-only errors must be reported independently. `frames`, `bits`, `errors` and
`crc` include complete, header-valid receptions even if they are late or
duplicates. Missing frames are erasures, not zero-error samples; a zero-error
BER acceptance run also requires zero erasures and reorders.
The software does not claim to measure line bit errors inside start/stop bits.

Host tests use ASan/UBSan and an independent standard CRC vector, PRBS period,
error injection, sequence loss/wrap, late and duplicate frames, and a 10000-frame
stream. AVR compilation checks toolchain compatibility, not interrupts,
sustainable throughput or hardware.
Reported static RAM excludes stack; local frame/diagnostic/checker structures and
ISR stack also consume RAM. Increase ring/diagnostic sizing only with a stack review.
