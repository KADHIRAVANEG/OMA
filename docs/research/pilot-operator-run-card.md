# First Gigabit session: operator run card

**Current state: no bench measurements.** Use this card to decide whether
the equipment and evidence path are ready for an actual comparison. The
first physical session checks the method at Gigabit Ethernet; it cannot
validate the modeled 32 Gb/s motherboard link.

| When | Record or check | Stop condition |
| --- | --- | --- |
| Before connecting | Freeze both switch/firmware/port/module paths, traffic directions and useful payload, the meter boundary for both switches, accepted rate mismatch and the smallest worthwhile energy difference. On the isolated first bench [connect only the selected inter-switch path](pilot-physical-path.md#separate-module-population-from-forwarding-path); record the unused path separately. | Missing equipment, capacity, instrument or path attribution: leave the comparison unstarted. |
| Before metered controls | Rehearse one inter-switch disconnect/reconnect on the isolated setup. Verify the actual two port histories, one shared action ID and usable time coverage. See [witness check](pilot-reconnect-readiness.md#verify-the-witness-before-metering). | If the observer misses the operation, cannot distinguish the ports or cannot bound the history, keep the session as a rehearsal. |
| Before comparing media | Run same-medium linked-idle and loaded reconnect controls, at least two distinct physical reconnects per medium/profile. Reserve [separate before/after windows](pilot-bench-readiness.md#reserve-the-shakedown-window-budget). Save actual switch states, meter intervals and receiver records. Check [reconnect repeatability](pilot-reconnect-readiness.md). | If timing, instrument resolution or drift can swamp the planned difference, stop after the rehearsal. |
| Before accepting a copper/fiber leg | Verify the independent acquisition can retain the **entire accepted meter window** in **both traffic directions**: delivered useful counts, scope, clocks, exclusions and positive coverage evidence. Budget the retained files and meter exports. | A capture slice, file-cap hit, unbound export or unknown receiver cuts coverage. Keep the rejected leg; do not shorten only that leg, change its workload, or rank media. |
| After controls pass | Use the [run sheet](pilot-run-sheet.md) for the predeclared mirrored block. Record actual accepted windows and capture IDs. Evaluate [matched service and paired energy](paired-link-measurements.md). | If service is unmatched, the comparison is unqualified. If matched but the bounded energy difference overlaps the decision threshold, report it unresolved. |

Before accepting a lab meter, check [where its W and Wh specifications
apply](pilot-meter-operating-range.md). An unfamiliar export can also be
checked against [an independent energy reference](pilot-meter-transfer-check.md).

For each accepted interval, attach [the actual metered AC input roster](pilot-ac-input-roster.md).

Keep the actual equipment list, frozen plan, untouched raw exports, scoped
meter and receiver reports, excluded windows with reasons, and the analysis
revision together. [The first bench protocol](pilot-bench-readiness.md)
describes the evidence and exit note; reports from the bench supersede this
planning card, not the other way round.

See the [iperf3 UDP evidence boundary](pilot-iperf-udp-evidence.md) before
using traffic-tool summaries to qualify a metered window.
If using packet capture for diagnostics, check the
[packet-capture evidence boundary](pilot-packet-capture.md) separately.
Also screen [the analyzer egress budget](pilot-span-budget.md) before relying on
a bidirectional trace for diagnostics. If recording optional switch RMON
statistics, [keep the scoped error categories separate](pilot-counter-evidence.md#conditional-switch-rmon-evidence);
a zero CRC Align Errors delta alone does not cover every frame length.

## Optional: exercise the file path before connecting hardware

The [six-case offline replay](pilot-replay-suite.md) verifies boundary,
reconnect and timing decisions before collecting data. It is a software
rehearsal only; a passing replay does not admit a real bench run.

The [Linux-local control](pilot-sender-offer.md#replay-both-sides-locally-before-the-bench)
is two anonymous Unix-domain messages. It verifies that a CRC-valid wrong-size
receipt is insufficient against the planned offer. It uses no IP, instrument,
Ethernet port or real workload and is not a prerequisite for the physical run.

The [bidirectional local rehearsal](pilot-local-duplex.md) extends this to
4096 messages per direction and checks exact planned bytes separately from
valid lengths and CRCs. It still does not qualify a loaded interval.

A [single-pass raw-file audit](pilot-streaming-raw-replay.md) can process a
larger offline export without materializing the normalized CSV. It has no
coverage or writer attestation and does not solve live acquisition.

The [incremental Linux-local acquisition control](pilot-local-stream-acquisition.md)
retains both sender and receiver files while the finite workload runs, then
reopens files for offline analysis. It does not validate a real loaded collector.

The [eight-run independent-offer rehearsal](pilot-local-repeatability.md)
separates planned offers, local admission and exact retained receipts. In
that experiment a planned collector pause reduced exact deliveries from
799/800 to 585/800 per direction across four trials per condition; the
denominator includes skipped offers and local refusals. This is software
evidence, not a switch loss rate. Verify actual scheduled offers and
collector retention independently before interpreting a hardware result.

Do not use the small raw-bundle replay as the collector for a loaded leg. At
an illustrative 800 Mb/s of useful data per direction with 1448 useful octets
per packet, the 100,000-attempt reader covers at most 1.448 s, and the 16 MiB
raw bundle covers at most 5698 full-frame rows, or 82.51 ms, even before CSV
metadata. These ceilings are software limits, not available storage or measured
throughput. Apply the [storage inventory](pilot-capture-storage.md) to the
actual acquisition method, which must meet the independent full-window check.
If it cannot, record a rehearsal and withhold the ranking.

Check an intended profile against the optional replay limits:

```sh
PYTHONPATH=src python -m oma.pilot_replay_caps \
  --useful-bps 800000000 --duration-us 30000000 --useful-octets 1448
```

The screen uses a lower bound: one unique receipt per required packet, no
duplicate rows and no metadata in the hex byte total. A reported exceedance
rules out the small replay for that profile; no exceedance does not prove
the recorder, output format or complete capture is feasible.
