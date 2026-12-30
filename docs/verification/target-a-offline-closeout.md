# Target A - offline verification checkpoint, 25 December 2026

Copyright © 2026 Kadhiravan EG. All Rights Reserved.

## Decision

The review of the available A0 design and Target A firmware is complete for
the evidence categories listed below at baseline commit
`1af97a3c88a24de80e689614d141e8a74ce6ac10`.
This is a **blocked design candidate**, not a physically validated link.
The A0 optical operating window fails. The A1 subsystem reviews are not a
complete circuit or a replacement PCB. No lab access, independent hardware
sign-off, procurement, programming of physical hardware, or fabrication release
is claimed. Do not move directly from this checkpoint to board manufacture.

## Fresh independent replay of available tools

| Check | Actual result | Boundary |
|---|---|---|
| A0 KiCad 10.0.8 schematic ERC | 0 violations | Rule configuration, not physical operation |
| A0 KiCad 10.0.8 saved-board DRC and schematic parity | 0 violations, 0 unconnected items, 0 parity findings | Existing saved zone fill; no board rewrite |
| Host C protocol, GCC ASan/UBSan, leak detection disabled | PASS | Software controls, not UART or optical exposure |
| AVR GCC 7.3.0 ATmega2560 cross-build | PASS, .text 6274 B, .data 238 B, .bss 270 B | 6512 B program image including initialized data; 508 B static RAM, stack excluded |
| A0 reference optical calculation | Byte-identical to stored JSON; A-05 FAIL | 0.5 dB added loss is assumed, not measured |
| Frozen 20-case matched-link benchmark | Byte-identical SHA-256 `9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c` | Separate hypothetical 32 Gb/s study, not Target A |

The native rerun used a writable isolated KiCad home/configuration. Both JSON
reports were identical to the recorded reports except their run dates. The
host report differs only by the initial `mkdir -p build` line in a clean
checkout; the AVR report is unchanged. The tracked design files and evidence
reports were not modified. The existing [manifest](artifact-evidence.json)
still verifies using `python tools/record_hardware_evidence.py --verify`.
Historical HDL and mechanical results in [hardware checks](hardware-checks.md)
were not newly rerun for this checkpoint.

## Review disposition by requirement

Read these together with the original [hardware requirements](../requirements/hardware-requirements.md);
these are evidence dispositions, not changes to acceptance criteria.

| Requirement | Available offline evidence | Open acceptance evidence |
|---|---|---|
| A-01 independent directions | [UART interface](../interfaces/prototype-uart.md) defines intended cross-fiber link | Actual separately identified endpoints and logs |
| A-02 goodput | 74-byte frame, 64-byte payload, nominal 250 kbaud gives ideal 172973 bit/s per direction; [clock screen](../interfaces/prototype-uart.md#clock-only-qualification-screen-offline) | Independent timing, qualified payload delivery and no erasures, not nominal rate alone |
| A-03 rail voltages | [A1 supply/filter review](../architecture/target-a-a1-regulator-filter-review.md), [dual-window monitor](../architecture/target-a-a1-dual-window-review.md) | Loaded rail and transient measurements, final circuit review |
| A-04 current/dissipation | [A0 screen and A1 direction](../research/target-a-a1-path.md), conditional resistor bound only; [LED inhibit](../architecture/target-a-a1-led-inhibit-review.md) | Actual qualified drive envelope and worst-case temperature |
| A-05 received light | **FAIL**: A0 overload margin -1.4 dB, -2.4 dB with reserve; conditional reference loss window 2.9-4.1 dB | Qualified drive and calibrated bright/weak/dark measurements at common reference; A1 is not a passing substitute |
| A-06 initial exposure | [Directional exposure and raw capture checks](target-a-directional-exposure.md) | Both independently reconciled directions, at least 3000320 evaluated bits each and zero specified events |
| A-07 stretch exposure | 2996000256 complete-payload bits per direction minimum; duration floor 4 h 48 min 41 s rounded up at nominal rate | Independent complete documented epochs, not a one-hour trial or claimed physical BER |
| A-08 latency | Nominal serialization calculation is separate from endpoint latency | Actual scope thresholds and electrical-to-electrical latency |
| A-09 input power | Proposed 1.11375 W estimate is not a measurement | Metered rail current and complete adapter input boundary |
| A-10 thermal | Candidate component limits and historical mechanical envelope | Sustained worst-case activity and calibrated temperature evidence |
| A-11 outline/holes | Saved layout passes configured checks; historical mechanical reports | Supplier/fabricator tolerance review and calipers on actual board |
| A-12 handling | Bench checklist and design restrictions only | Physical safe construction and supervised inspection |
| A-13 fault detection | Native parser controls include CRC, header erasures, stale sequence, pause tail, console error gate and CRC-sealed records | Actual UART/optical interruption, peer pause/drain and reset continuity |
| A-14 cost | BOM planning target only | Dated complete quotes; no procurement |
| A-15 mating | [A1 pin/net review](../architecture/target-a-a1-interface-review.md) identifies housing and signal distinctions | Actual connector fit and calibrated repeatability; no assumed alignment tolerance |

## What the firmware replay established

The C fixture covers 10,000 clean frames, CRC and PRBS controls, byte/header
erasure recovery, stale/reordered sequences, TX tail gate, console error gate,
report CRC and all 65,536 two-byte CRC controls. It does not execute firmware
on two actual AVR endpoints. The compiled-instruction CRC review reduces the
cost of processing the longest report prefix without changing static RAM or
the wire protocol; it is not an estimate of observed CPU load. The
[firmware README](../../firmware/README.md) and
[directional exposure review](target-a-directional-exposure.md) document the
separate report integrity, continuity and counter-consistency checks.
A correct report CRC is neither authentication nor proof that a measurement
session actually occurred; local time and sequence progress cannot certify
peer transmission. The subsequent [octet-insertion replay](target-a-insertion-controls.md)
adds 153,600 independent native stream controls without changing firmware
or physical acceptance. The [AVR SRAM accounting](target-a-sram-audit.md)
adds an exact-build conditional stack budget, not measured SRAM use.

## Remaining A1 decisions before any schematic can qualify

- Resolve rail sequencing, power-off leakage and default-disabled TX/RX stages
  together, not just at isolated nominal component thresholds.
- Close the combined LED current/optical output/receiver load/time-domain
  envelope; [metrology requirements](target-a-optical-metrology.md) keep
  dynamic and DC measurements separate.
- Integrate and independently review the actual schematic, footprints, layout,
  mechanical chassis/ground and thermal/assembly risks, then rerun native rules.
- Independently qualify firmware on both physical endpoints and keep failed or
  incomplete windows in the evidence ledger.

These are blocked by design integration, independent review and physical
evidence. The measured Gigabit comparison and 32 Gb/s matched-link hypothesis
remain separate research boundaries.
