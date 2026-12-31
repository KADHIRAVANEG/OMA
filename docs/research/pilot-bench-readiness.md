# Gigabit copper–fiber pilot: first bench session

**Status: proposed, not measured.** The first session checks whether the
bench can resolve a useful difference. It does not attempt to validate the
32 Gb/s model, claim a motherboard energy saving, or characterize PHY BER.

Start with the [operator run card](pilot-operator-run-card.md) for the
first-session stop conditions and the boundary of the optional local replay.

## Freeze the scope before comparing media

| Record | Decision to write down before a comparison |
| --- | --- |
| Hardware | Two identified switches and traffic hosts; exact copper ports or modules, optical modules, fiber type and cable lengths. Record port electronics that differ, and [each optical cage population plus administrative/link/traffic state in both arms](pilot-physical-path.md#freeze-inactive-module-population). |
| Meter | Boundary, range, logging or display resolution, known timing offset, and accuracy at the actual load. Meter both switches together, including their AC supply losses; exclude traffic hosts unless both configurations are explicitly redefined. |
| Service | Speed, duplex, frame/payload sizes and useful bytes, separate offered rates in each direction, accepted rate mismatch, allowed loss, loss/late-packet window, and link options. |
| Decision | Smallest useful energy-per-bit saving, timing and settling bounds, independent block count, and the rerun or refusal rule. Preserve excluded rows. |

If copper and optics use different port circuitry or module power, this is a
comparison of the **two configured link systems**. It does not isolate
the media. An external converter pair changes the power boundary and is a
separate comparison.

## Run the shakedown in this order

1. **Confirm service can fit.** Use the [directional serialization
   check](pilot-ethernet-ceiling.md) on the planned payload profile.
   Leave headroom for the real link; it is not a throughput guarantee.
2. **Test the measurement chain with the same medium.** Leave the
   instruments and access links fixed. Record linked idle and one load.
   Disconnect/reconnect the same medium, restabilize and repeat both profiles.
   Schedule at least two distinct reconnects per medium/profile; one successful
   dry action alone is not a complete screen. Bind raw
   logs to the correct run using [capture records](pilot-capture-binding.md).
   Do not move to the comparison if meter resolution, clock alignment or
   reconnect variation can swamp the declared useful difference. Replay the
   [quantitative reconnect screen](pilot-reconnect-readiness.md) against
   the fixed plan before treating those controls as acceptable.
3. **Capture counterbalanced blocks.** Draft a [run sheet](pilot-run-sheet.md)
   that fits setup and swap time. Record actual timestamps and link
   transitions, not just the order planned on paper. Check [timing
   balance](pilot-timing.md) and [settling and link state](pilot-transition-history.md).
   For a Linux traffic host, consider the optional [local suspend witness](pilot-linux-clock-continuity.md). It does not replace receiver or meter checks.
   A late window can defeat cancellation even with the correct order.
4. **Qualify before estimating savings.** Reconcile [sender and receiver
   evidence](pilot-receiver-evidence.md) in each direction and
   [bound meter coverage](pilot-meter-coverage.md) over the same window.
   Use [scoped counter diagnostics](pilot-counter-evidence.md) to troubleshoot,
   not to adjust the receiver count or qualify the link.
   Use [the paired comparison rules](paired-link-measurements.md) and
   [the practical savings threshold](pilot-practical-savings.md).
   The [loaded single-pair replay](pilot-loaded-join.md) gives exact positive
   and withhold controls without requiring instrument access.
   Report separately a service failure, missing/invalid evidence, an
   unresolved energy difference, and a qualified saving; none are interchangeable.

## Reserve the shakedown window budget

The [reconnect plan and control reuse checks](../../src/oma/pilot_reconnect.py)
require distinct, nonoverlapping meter observations: every attempt has its
own before and after window, and the same physical event cannot be counted
twice within a medium/profile. For the minimum two profiles (linked idle
and one qualified load) and two controls per profile, reserve:

| Declared scope | Minimum paired controls | Separate meter windows |
| --- | ---: | ---: |
| One medium only | 4 | 8 |
| Copper and fiber | 8 | 16 |

These are planning lower bounds, not measurements or the later eight-run
copper/fiber comparison block. If every accepted meter window is T seconds,
the respective observation time alone is 8T or 16T. Add the actual
reconnect, settle, workload transition, export and recovery time separately.
Extra rejected attempts or additional profiles increase the budget. The [Wh export slot screen](pilot-meter-display-export.md#screen-the-available-bench-slot)
combines this roster with the instrument's documented increment and the
allocated rounding term before reserving bench time.

One common reconnect can support an idle and a loaded control for the same
medium only when each has distinct before/after meter windows and the
complete event history supports both. For example, the ordering idle before,
load before, witnessed reconnect, settled idle after, qualified load after
uses four windows and one event; repeat with a separate event and new
windows. Do not reuse the previous after window as the next before window
or treat two port reports as two reconnects. If a shared event cannot be
witnessed across both profiles, schedule separate physical actions.
The [control-reuse regression tests](../../tests/test_pilot_reconnect.py)
check these distinctions; the actual schedule and power resolution still
require a real instrument and operator. If time or coverage is insufficient,
finish the session as a rehearsal rather than reducing the roster.

## First-session exit note

Record actual switch and meter models, both negotiated link states,
accepted/rejected run IDs, paired meter coverage, and the largest observed
same-medium spread. Give one outcome: **ready to compare**, **resolve an
identified setup issue**, or **cannot resolve the planned saving with this
bench**. Attach raw logs and the analysis version. A successful shakedown
is evidence of bench readiness, not evidence that fiber is lower-energy.

To check whether Ethernet power-saving settings confound the proposed
comparison, use the separate [operational EEE profile gate](pilot-eee-profile.md).
