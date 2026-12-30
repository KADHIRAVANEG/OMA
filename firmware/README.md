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
Commands `p`, `s`, `r` request a frame-boundary pause, resume TX and
request a locally gated receive counter reset.
Counters are reported once/second with `ms`, `frames`, `good`, `bits`, `errors`,
`gaps`, `reorder`, `crc`, `hdr`, `uart`, `overrun`, `up`. `bits` and `errors` are high32:low32
unsigned pairs: combine as high*2^32+low. `up` means a framed receive within 100 ms;
it is not an error-free quality certification. A successful receive reset does not reset the running TX sequence. Counter rollover must be considered for long runs. For the revised receiver,
`gaps` and `reorder` describe payload-qualified sequence evidence, not merely
header-CRC-valid candidates. A corrupted candidate can contribute raw mismatch or
CRC evidence and later a missing qualified sequence; these are not disjoint
error totals. Record the firmware revision and do not combine older and revised
sequence-counter definitions in one epoch.

Goodput = delta(good)*512 / elapsed seconds from endpoint ms, with a separately
calibrated time reference. The [clock-only screen](../docs/interfaces/prototype-uart.md#clock-only-qualification-screen-offline)
shows why comparing local UART timing with the local timer is not independent
calibration. UART framing/parity/overrun, discarded headers, sequence
loss and CRC-only errors must be reported independently. Payload BER denominator
includes only header-validated received frames; missing frames are erasures, not
zero-error samples. Error-free payload acceptance requires zero erasures as well as bit errors,
**in each direction independently**. Do not pool A and B receiver counters.
Use the [directional exposure control](../docs/verification/target-a-directional-exposure.md)
only after TX/RX epoch reconciliation; its conditional bound is not PHY BER.
The software does not claim to measure line bit errors inside start/stop bits.

Host tests use ASan/UBSan and an independent standard CRC vector, PRBS period,
error injection, sequence loss/wrap and a 10000-frame stream. AVR compilation
checks toolchain compatibility, not interrupts, sustainable throughput or hardware.
Reported static RAM excludes stack; local frame/diagnostic/checker structures and
ISR stack also consume RAM. Increase ring/diagnostic sizing only with a stack review.
The [exact-build SRAM accounting](../docs/verification/target-a-sram-audit.md)
separates static storage, bounded call paths and non-nesting interrupts;
it does not establish measured high-water usage.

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
cursor advances only for forward modular deltas smaller than half the 32-bit
space (or the initial qualified frame), preserves forward gaps, and excludes stale
or ambiguous half-space candidates from goodput. Late candidates still contribute
to raw framed-candidate mismatch/CRC evidence; a late frame does not erase the
previously observed gap. An invalid candidate does not change the cursor. The
sequence counters include only candidates whose payload CRC and deterministic
payload both pass; corrupt frames remain in the framed-candidate and mismatch
counters. The host controls cover wrap and the ambiguous half-space
case. A real run must reject epochs with gaps/reorder/CRC/PHY/UART events under
the existing acceptance rule. This is not an authenticated replay-defense protocol
or evidence of physical BER.

## Coordinated pause and receive epochs (host-tested control)

After a pause request, transmit the remainder of the current OMA frame,
then stop offering bytes until the local USART has finished its last character.
The ATmega2560 [datasheet UCSRnA Tx complete flag](https://ww1.microchip.com/downloads/en/devicedoc/atmega640-1280-1281-2560-2561-datasheet-ds40002211a.pdf#page=219)
distinguishes the data-register-empty indication from the transmit-complete
condition. This firmware clears TXC1 after each UDR1 write inside a short
atomic block and only acknowledges pause after the OMA frame boundary and
fresh transmit-complete evidence. Host controls cover every pause position
from before the first byte through the final queued byte, intermediate
wire drain, resume, and reset refusal while the tail remains pending.
Cross-compilation and the host state test do not establish actual interrupt
latency or UART timing.

New diagnostics are `epoch` (accepted receive-reset count since boot),
`paused` (local frame boundary and transmit tail drained), `txseq`
(current prepared TX sequence; next sequence when paused), `rxq` (snapshot
of queued receiver bytes), `rxpending` (hardware RXC snapshot),
`resetrefused` and `diagfault` (both cumulative since boot). A reset is
refused unless local TX is paused, the receive ring empty and RXC clear.
A refused reset leaves the receive epoch and counters unchanged.
A buffered diagnostic line retains the epoch at which it was formatted;
do not relabel older lines after a reset. A diagnostic truncation/format
failure drops that report and increments diagfault. A USART0 receive error
(FE, DOR or UPE) discards that command byte and also increments diagfault;
it is not counted as a Target A optical UART1 error. The larger buffer
consumes additional stack space, not measured static RAM.

The operator must establish **both** endpoints' fresh pause acknowledgments
and a stable drained receiver state before requesting either reset.
Then wait for each accepted new epoch and an error-free baseline report,
resume both, and retain both actual start/end observations. At the end,
request pauses, wait for both fresh acknowledgments and receiver drain,
and reconcile counters by epoch and transmitted sequence increments.
Local reset gating does not prove the peer paused, does not define
simultaneous time, and cannot exclude in-flight optical/receiver data
or a boot during the measurement. Invalidate the pair on discontinuity,
refusal, missing capture or diagnostics fault. No physical run has occurred.

## Header erasure and qualified sequence cursor

A separate native host sweep removed one header byte (offset 0-7) in
each four-frame sequence starting with sequence 0 through 65535, then fed
the next two intact frames. On the previous receiver, 3 of 524288
cases had too few good frames or an incorrect final cursor: sequence
26150 at erased offset 3, and sequence 32246 at offsets 4 and 5.
The shifted header happened to satisfy its header CRC, but its complete
candidate failed the payload CRC and deterministic payload comparison.

For sequence 26149, 26150 (offset 3 removed), 26151 and 26152,
the previous receiver counted one good frame, four candidates, one
bad payload CRC, 258 mismatch bits, 1711249920 sequence gaps and
two reordered frames. The false header advanced expected_sequence to
1711276071 before checking the payload. Both following exact frames
were then classified as stale. The revised receiver admits only
payload-qualified frames into its sequence cursor, recovers the two
intact following frames, records one missing qualified sequence, and
retains the bad CRC and 258 mismatched bit positions. A damaged
initial candidate also cannot establish the initial sequence reference.
An actual corrupted interval remains ineligible for zero-event exposure.

The regular native tests include all three specific collision
regressions and the initial damaged candidate. The optional broader
optimized host sweep is reproducible from this directory:

```sh
cc -O2 -Wall -Wextra -Werror -Iinclude src/oma_protocol.c tests/header_erasure_sweep.c -o /tmp/oma-header-erasure-sweep
/tmp/oma-header-erasure-sweep
```

This is a finite software-control space (four consecutive generated
frames, a single header-byte deletion, and a bounded starting sequence
range), not a proof of arbitrary corruption recovery. The wire format,
raw compared-bit denominator, payload mismatch and CRC reporting are
unchanged; no physical measurements or flashed endpoint.

## Console command integrity

The prior firmware examined RXC0 but consumed UDR0 without testing
the corresponding receive error flags. In that source, a readable
error-marked `s` would resume a paused endpoint; a readable error-marked
`r` could request an epoch reset if the other local gates passed.
DOR can also indicate that earlier console bytes disappeared. Neither
case is an observed hardware incident.

The [ATmega2560 datasheet, DS40002211A section 22.7.4, p. 212](https://ww1.microchip.com/downloads/en/devicedoc/atmega640-1280-1281-2560-2561-datasheet-ds40002211a.pdf#page=212)
specifies that FE, DOR and UPE accompany the buffered receive byte,
and reading UDR advances that buffer. Sample UCSR0A before UDR0, then
discard every error-marked byte regardless of its value. The existing
`diagfault` counter records the console fault without clearing the
receiver epoch or altering the transmit state; the paired exposure
must be invalidated if diagnostic faults are present. This preserves
the diagnostic line format. UPE is normally zero in the 8N1 configuration,
but the gate also refuses a byte if parity error is indicated.
Clean pause/resume and reset request behavior is unchanged; reset still
requires the existing local pause/drain gate and peer reconciliation.

The native control checks all 256 byte values with an error indication
in both pause-request states. It also checks the clean commands and
the rejected reset/resume while paused. This proves the portable
command dispatch behavior. In the checked AVR GCC 7.3.0 binary,
UCSR0A (0xC0) is loaded before UDR0 (0xC6); the saved status
is masked with 0x1C before dispatch. This compiler check does not establish
detection latency, actual USART error flags or host USB delivery. An unflagged byte corruption or missing
command can still occur; the fresh epoch and pause evidence remain
necessary. No physical testing or flashing has taken place.

## CRC-sealed diagnostic records (revised console format)

The reference [ArduinoCore-avr 1.8.6 USB-serial bridge source](https://github.com/arduino/ArduinoCore-avr/blob/1.8.6/firmwares/atmegaxxu2/arduino-usbserial/Arduino-usbserial.c#L204-L242)
shows a UART reconfiguration on line-encoding changes, a receiver ISR
which forwards a byte without reporting its UART error flags, and
DTR-dependent reset signaling. Actual bridge firmware on the purchased
board is unverified. A clean endpoint diagfault alone cannot account
for corrupted or missing records after the endpoint transmitter.

The revised endpoint appends `report=<uint32>` to the previous
space-delimited record, then ` linecrc=<four lowercase hex digits>\n`.
The report ordinal starts at 1 after boot, advances for each formatting
attempt including a failed one, and wraps modulo 2^32. CRC16/CCITT-FALSE
covers every byte from `ms=` through the last report digit, excluding
the separator before linecrc and the trailing LF. The optical wire
frame remains unchanged. A format/seal failure drops the line and
increments diagfault. The index advances only on actual formatting
attempts; delayed report generation while the previous line is queued
can leave a time gap without an ordinal gap. Inspect the actual ms
sequence and the host receipt times separately. The maximal canonical prefix is 334 bytes, the
CRC suffix and LF add 14, and the NUL fits within the 352-byte buffer
(32 bytes larger than before). This does not measure stack high-water,
interrupt delay or sustainable streaming rate.

Retain raw binary console captures separately per identified endpoint
and uninterrupted host session. Do not silently normalize CRLF, repair
lines, skip failed CRCs or use older unsealed reports as revised proof.
On a capture containing only complete records:

```sh
PYTHONPATH=src python -m oma.target_a_console path/to/endpoint-console.log
```

The validator checks exact field order, canonical unsigned values and
ranges, raw CRC and consecutive report attempts including wrap. It
rejects an internal missing, duplicated, reordered, truncated or
malformed record; even a plausible numeric change with stale CRC is
rejected in the synthetic controls. It does not establish the start
or end was captured, identify an unnoticed boot or prove command
delivery. A CRC collision is possible and this is not authentication.
Known boot/device binding, independent session continuity, fresh pause
and epoch evidence, counter reconciliation, channel metrology and
separate payload exposure acceptance remain mandatory. Use no reported
optical power or BER from these controls. Native and AVR tests establish
software behavior only; no USB bridge, physical endpoint or lab test
has been run.

## CRC execution-cost review (compiled instructions, no board measurement)

The diagnostic seal introduced a CRC over up to 334 ASCII bytes.
Because the main loop also generates and parses optical frames, a
long uninterrupted CPU operation can delay servicing its UART ring.
Replace the bit-at-a-time CRC step with a generated 256-entry
CCITT polynomial table. Entry i is the result of eight zero-bit
polynomial steps from i shifted left 8 bits; each data byte selects
the table entry using the current high CRC byte XOR the incoming byte.
The polynomial, initial value, wire bytes and diagnostic CRC syntax
are unchanged.

The larger table is 512 bytes in AVR program memory (not SRAM).
The checked ELF locates it at byte address 0xE4, and the build checks
the full table stays in the first 64 KiB, as the near LPM lookup
cannot address flash above that range. The original and revised
AVR GCC 7.3.0 `-Os` builds have .text 5756 and 6274 bytes respectively,
.data 238 and .bss 270 bytes in both. This is a flash-versus-time
tradeoff, not a measurement of stack or total board power.

Count the checked disassembly using the
[Microchip AVR instruction timing table](https://onlinedocs.microchip.com/oxy/GUID-0B644D8F-67E7-49E6-82C9-1B2B9ABE6A0D-en-US-23/GUID-BA59618D-4850-490B-B176-0BCC3D9438A1.html)
and [ATmega2560 datasheet, sections 7.8.1 and 8.1](https://ww1.microchip.com/downloads/en/devicedoc/atmega640-1280-1281-2560-2561-datasheet-ds40002211a.pdf#page=19).
For the original function, per byte: loop test 4 cycles, load
and setup 6, eight bit steps 79-103 (each 10 or 13 cycles
except the final branch saves one), loop jump 2. Revised: test 4,
internal RAM load 2, eight ordinary setup instructions 8,
two flash loads 6, two XORs 2 and loop jump 2. Both have five
entry cycles plus three final test cycles and five return cycles
on this MCU with a three-byte return address. Exclude caller
setup/call, interrupts and other code.

| CRC input length | Original body cycles (bound) | Revised body cycles |
|---:|---:|---:|
| 6 header bytes | 559-703 | 157 |
| 64 payload bytes | 5837-7373 | 1549 |
| 334 diagnostic prefix bytes | 30407-38423 | 8029 |

At 16 MHz, the longest prefix CRC alone is 1.9004-2.4014 ms in
the original code versus 0.5018 ms in the revised code. One
250000-baud 8N1 character period is 40 us (640 cycles). This
reduces the CRC-only work from about 47.51-60.04 such periods to
12.55; these are equivalent time units, not a measured count
of received bytes, ring occupancy or lost frames. Other costs
include formatting, UART ISR and foreground scheduling, recovery,
and TX generation; an interrupt can extend elapsed time. Scope
and actual sustained bidirectional load qualification are still
required. Do not treat this as physical throughput or BER evidence.

The usual native sanitizer test checks all 65,536 two-byte input
prefixes against an independent bit-step reference. The optional
optimized exhaustive host sweep shows those prefixes reach all
65,536 CRC states, then tests every possible third byte for each
state, covering all 16,777,216 transitions:

```sh
cc -O2 -Wall -Wextra -Werror -Iinclude src/oma_protocol.c tests/crc_equivalence_sweep.c -o /tmp/oma-crc-equivalence-sweep
/tmp/oma-crc-equivalence-sweep
```

Rebuild and inspect `avr-objdump -d build/oma_mega2560.elf` and
`avr-nm -S build/oma_mega2560.elf` if the toolchain or flags
change; timings refer only to these reviewed binary instructions.
No endpoint has been flashed and no physical tests have occurred.

## Independent single-octet insertion replay

The separate [Target A insertion controls](../docs/verification/target-a-insertion-controls.md)
replay 153,600 bounded native streams with an independent encoder and
exact delivery oracle. They do not change firmware or establish physical reliability.
