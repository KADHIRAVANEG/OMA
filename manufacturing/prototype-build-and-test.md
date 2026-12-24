# Target A controlled build and laboratory procedure - Proposed

No material has been purchased, fabricated, assembled or measured. Authorized
people/facilities must execute these steps after the release gate is signed.

1. Obtain current manufacturer datasheets, authorized quotations and samples for
   two adapters/endpoints/two optical cables; confirm MPNs and part revisions.
2. Independently review schematic, polarity, main-device pin numbers, UART mapping,
   5-V isolation from USB, copper rules and all footprints against actual samples.
3. Before custom PCB release, characterize purchased eval modules if available:
   source TTL patterns, scope high-impedance outputs and measure optical power.
   Close both sensitivity and overdrive margins by verified current/attenuation.
4. After approved CAM review, fabricate boards and inspect holes, annular rings,
   polarity marks, opens/shorts and board thickness. Record serial numbers/photos.
5. Assemble low-profile passives first, then regulator and logic, then optical
   housings under the manufacturer's permitted solder/cleaning process. Do not
   reflow HFBR modules. Keep port caps fitted and observe ESD controls.
6. With all supplies disconnected, inspect solder joints and test power/ground
   continuity and reverse input behavior. Confirm no electrical connection at
   optical retaining/open pins and no bridge between adapter and endpoint 5-V rails.
7. Use isolated SELV bench power (9–12 V DC), current limit initially 50 mA with
   optical TX held idle. Verify regulated rail before increasing limit (maximum
   planned adapter budget 200 mA; current limit ≤250 mA). Stop for unexpected draw.
8. Connect local ground first, power endpoint USB separately, verify logic and
   rails, then connect UART. Do not drive UART into an unpowered adapter. Inspect
   dark/illuminated receiver levels and TX current before data operation.
9. Cross A-TX→B-RX and B-TX→A-RX, verify optical power window at both receivers,
   then program the reviewed firmware via the board's documented procedure.
10. Record both electrical diagnostic ports at nominal 115200 baud. Send `p`
    to both endpoints and verify fresh `paused=1` plus drained `rxq=0` and
    `rxpending=0` after the actual peer and path settle. Use `r` only then;
    wait for each new `epoch` and verify counters and diagnostic continuity.
    Resume with `s`; retain actual monotonic times and sequence/counter values.
    At the end, pause both again and capture drained final reports in the same
    epochs. Do not infer synchronized windows from commands alone. Any refused
    reset, diagnostic fault or session discontinuity invalidates the pair.
    Check both directions before calling initialization successful.
11. Measure useful goodput from clean payload frames, scope converter propagation
    separately from 2.96-ms frame serialization, and log supply power/temperatures.
12. Accumulate ≥3 million evaluated payload bits with zero bit errors, bad CRC,
    bad headers, sequence gaps/reorders, UART/ring overruns before the initial BER
    screen. Record 95% exact zero-error bound; discarded bits are not successes.
13. Unplug/replug each cable; confirm inactivity diagnostics and recovery/resync,
    logging gaps rather than hiding them with retries. Run 100 resets, ten mating
    cycles and a one-hour screen at 20–30°C. Stretch BER testing requires hours.
14. Archive raw serial logs, scope traces, calibrated instrument IDs, measured
    optical power, ambient/case temperature, current, board revision and firmware
    hash. Only after review may individual requirements be marked Tested/Validated.

Equipment: current-limited supplies, DMM, two-channel scope with high-impedance
probes, appropriate optical power meter/coupling adapters for 660-nm POF, digital
endpoint USB logging, ESD station and contact temperature probe. Optional calibrated
pattern/BERT equipment gives an independent line-error measurement.

Safety: do not look into any optical port or use magnifiers/microscopes on an
energized connector. Keep fibers enclosed/capped, avoid fractured ends, and do not
substitute laser emitters. Datasheet historical Class-1 LED classification does
not certify the completed apparatus; follow current applicable local optical
safety procedures under a qualified supervisor. No mains wiring or exposed power
conversion beyond SELV is part of this prototype.

Troubleshooting: no light → check enable/polarity/current; stuck RX → check pull-up
pin and received power; random errors → scope rail/logic/rise time and inspect fiber;
sequence gaps with clean payload → examine overruns/CPU service; repeated bad header
→ verify baud/clock/polarity. Never fix overdrive by uncharacterized fiber damage.

For a fair electrical baseline, use the same endpoints, firmware, UART rate,
packet size, payload pattern, measurement interval and error/erasure criteria with
a short reviewed electrical connection replacing each optical direction. Establish
a common ground and documented safe wiring before power. Measure both incremental
transport power and total endpoint-plus-transport power, retaining scope/grounding
conditions. Do not infer optical superiority from byte counters or nominal rates;
the first prototype targets testability, not competitive high-speed performance.
