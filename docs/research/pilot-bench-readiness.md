# Gigabit copper–fiber pilot: first bench session

**Status: proposed, not measured.** The first session checks whether the
bench can resolve a useful difference. It does not attempt to validate the
32 Gb/s model, claim a motherboard energy saving, or characterize PHY BER.

Start with the [operator run card](pilot-operator-run-card.md) for the
first-session stop conditions and the boundary of the optional local replay.

## Freeze the scope before comparing media

| Record | Decision to write down before a comparison |
| --- | --- |
| Hardware | Two identified switches and traffic hosts; exact copper ports or modules, optical modules, fiber type and cable lengths. Record port electronics that differ. |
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
   Disconnect/reconnect the same medium, restabilize and repeat. Bind raw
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

## First-session exit note

Record actual switch and meter models, both negotiated link states,
accepted/rejected run IDs, paired meter coverage, and the largest observed
same-medium spread. Give one outcome: **ready to compare**, **resolve an
identified setup issue**, or **cannot resolve the planned saving with this
bench**. Attach raw logs and the analysis version. A successful shakedown
is evidence of bench readiness, not evidence that fiber is lower-energy.

To check whether Ethernet power-saving settings confound the proposed
comparison, use the separate [operational EEE profile gate](pilot-eee-profile.md).
