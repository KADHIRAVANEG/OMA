# Prepare and screen a cumulative energy export

Use this offline adapter only for a **meter-owned cumulative real-energy**
channel. Do not paste point power (W), apparent energy (VAh), host log elapsed
time, or a spreadsheet integral of power polls into the counter field.
The output is a display-rounding screen, not qualified input for an OMA
energy comparison.

1. Export or transcribe two instrument records at the accepted traffic
   boundaries. Preserve the unedited original. Record the electrical
   boundary and actual channel, accumulator epoch, both timestamps mapped to
   the accepted clock, and the evidence that accumulation did not stop,
   reset, roll over or become ambiguous between them. Enter the evidence
   reference under `continuity_witness`; leave it `null` when unknown.
2. Copy the actual unit and decimal value from each row. Record the documented
   increment and the known convention (`nearest` or truncation toward zero
   for nonnegative readings, `truncate`). The last printed digit alone does
   **not** establish the resolution. The adapter accepts strings with a dot
   decimal separator, no grouping, optional scientific notation and exactly
   `mWh`, `Wh`, or `kWh`. A change in exported units can be normalized
   only when independent records show the same accumulator continued.
3. Check what the instrument does during range changes, invalid samples
   and data-update transitions. For one concrete example, see the
   [WT310E series manual, integration and stored data sections](https://cdn.tmi.yokogawa.com/1/6196/files/IMWT310E-01EN.pdf).
   Model documentation is not proof of settings actually used or of
   meter support during this specific window. Apply [coverage and
   range provenance](pilot-meter-integration-provenance.md), accuracy at the
   actual low load, clock conversion/edge uncertainty and common boundary
   independently before generating any qualified integrated bin.

```sh
PYTHONPATH=src python -m oma.meter_display_io \
  docs/research/fixtures/pilot-meter-display-synthetic.json
```

The invented readings 1.230 Wh and 2.550E3 mWh represent a nominal 1.320 Wh
difference. With documented nearest-rounding steps of 0.001 Wh and 1 mWh,
that is 1.319–1.321 Wh before accuracy, timing or provenance checks; the
reported bounds are 4,748,400,000–4,755,600,000 microjoules. The
`qualified_energy` field remains null by design. Unknown continuity
withholds even the display-only interval, rather than treating the latest
reading as the energy used by that trial. No instrument or switch
was used to produce this fixture.

## Set a window length before comparison

For equal windows, two nearest-rounded readings per medium with fixed
steps of 0.01 Wh each give a worst-case paired resolution contribution of
0.12 W at 600 s. To limit **that term alone** to 0.025 W, use at least
2880 s (48 minutes) per medium or seek a finer verified readout.
`oma.meter_counter.minimum_equal_duration_us` computes the minimum in whole
microseconds without rounding down. This is not a prescribed trial
duration or a detection threshold; longer windows do not remove fixed
calibration errors, input confounds, or unbounded alignment. A service-only
shakedown is still useful if the expected difference cannot be resolved.

## Screen the available bench slot

The [minimum same-medium shakedown roster](pilot-bench-readiness.md#reserve-the-shakedown-window-budget)
requires eight separate accepted meter windows for one medium or sixteen for
both, before the later comparison block. For equal windows and four
nearest-rounded cumulative Wh readings with the same documented increment
q, the paired mean-power rounding contribution is bounded by 7200q/T W
(T in seconds). Allocate only a part of the reconnect allowance to this
term; keep the other uncertainty and real variation separate.

For an **illustrative** rounding contribution budget of 25 mW:

| Documented increment | Minimum each window | Eight windows | Sixteen windows |
| --- | ---: | ---: | ---: |
| 0.01 Wh | 48 min | 6 h 24 min | 12 h 48 min |
| 0.001 Wh | 4 min 48 s | 38 min 24 s | 1 h 16 min 48 s |

These are observation-time lower bounds, excluding the dry reconnect,
setup, settling, profile transitions, failed attempts, export and later
comparison. They are not pilot specifications or measured durations.
The reverse calculation is useful before booking: for an invented two-hour
session with 30 min reserved for non-observation work, at most 5400 s is
available for the windows. At the same illustrative 25 mW allocation,
the common increment must be at most 0.00234375 Wh for eight equal windows,
or 0.001171875 Wh for sixteen equal windows, from q <= (0.025 W)T/7200.
A finer increment only clears this one arithmetic necessity.

Before reserving a full comparison session, request or retain one
representative timestamped active-Wh export from the actual instrument,
including the documented step and rounding convention over the intended
accumulator span (precision can change with magnitude). Confirm this step
in the export, not a model name or a display photograph alone. If the
rounding-only lower bound cannot fit, choose a finer verified export or
use the available time for a rehearsal without ranking the media.
Do not assume that sessions on different visits share a continuous
accumulator epoch, setup or measurement boundary.
