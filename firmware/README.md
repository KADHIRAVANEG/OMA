# Target A endpoint firmware - Designed / host-tested, not hardware-tested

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
calibrated time reference. UART framing/parity/overrun, discarded headers, sequence
loss and CRC-only errors must be reported independently. Payload BER denominator
includes only header-validated received frames; missing frames are erasures, not
zero-error samples. BER acceptance requires zero erasures as well as bit errors.
The software does not claim to measure line bit errors inside start/stop bits.

Host tests use ASan/UBSan and an independent standard CRC vector, PRBS period,
error injection, sequence loss/wrap and a 10000-frame stream. AVR compilation
checks toolchain compatibility, not interrupts, sustainable throughput or hardware.
Reported static RAM excludes stack; local frame/diagnostic/checker structures and
ISR stack also consume RAM. Increase ring/diagnostic sizing only with a stack review.

## Byte erasure recovery (host controls)

After a bad header, CRC failure, or deterministic payload mismatch, retain the
earliest plausible suffix from the failed candidate. A complete embedded header
must pass its header CRC; an incomplete candidate waits for the remaining bytes.
The wire format is unchanged. This prevents the parser from discarding a following
sync byte already consumed to fill a shortened frame.

A regression on the older parser dropped frame 2 when byte 15 of frame 1 was
removed. The revised host tests exercise one-byte losses at every payload/CRC
offset for the 127 PRBS seeds, several multi-byte erasures, and a truncated
false header. In one concrete host case (sequence 125, erased byte 30) the shifted
candidate has 168 payload mismatches while its CRC still passes. The receiver
must use the deterministic comparison as well as CRC before accepting a frame.
The next intact frame is recovered in that case without counting the corrupted
candidate as good. The 168 mismatched bit positions are not 168 physical bit flips.

This is bounded parser recovery evidence, not a proof for arbitrary corrupted
streams or an AVR timing measurement. A header CRC can collide, and complete
candidate counters, payload mismatch, UART errors, dropped frames and recovery
must be retained separately. A real damaged interval cannot be used to claim
a physical BER or error-free delivery. No endpoint has been flashed or tested.

Run `tools/check_firmware.sh` from the repository root to refresh the two
recorded software logs only after both the host controls and AVR build pass.
Then regenerate the evidence summary for the reviewed inputs; neither log is
physical validation. Preserve prior logs if a tool fails.

## Sequence high-water mark and useful delivery

The older receiver counted a stale/replayed CRC-valid frame as good and moved
its expected sequence backwards. With accepted sequence 0, 1, stale 0, then 2,
that behavior produced a false gap and overcounted good payload. The receive
cursor now advances only for forward modular deltas smaller than half the 32-bit
space (or the initial candidate), preserves forward gaps, and excludes stale
or ambiguous half-space candidates from goodput. Late candidates still contribute
to raw framed-candidate mismatch/CRC evidence; a late frame does not erase the
previously observed gap. The host controls cover wrap and the ambiguous half-space
case. A real run must reject epochs with gaps/reorder/CRC/PHY/UART events under
the existing acceptance rule. This is not an authenticated replay-defense protocol
or evidence of physical BER.
