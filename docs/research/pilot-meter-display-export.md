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

## Conditional export example: Hioki PW3335

If a lab actually offers this candidate meter, consult its
[communication manual PW3335A985-01](https://www.hioki.com/sites/default/files/2021-04/PW3335A985-01.pdf),
printed pp. 13, 40, 68-69, 73-74 and 77. A representative trace from a
supervised short test is needed before choosing the export format; no
PW3335 access, configuration or readings are established here.

| Read-only query candidate | Evidence to retain |
| --- | --- |
| `:INTEGrate:TIME?` | Programmed integration timer in hours and minutes, not elapsed acquisition |
| `:MEAS? WP,TIME,STATUS` | Signed cumulative active energy (Wh), reported elapsed integration time in whole seconds, and instantaneous warning status |

The second query follows the documented direct item-selection grammar;
it is not a live-verified response. Preserve the exact command, raw
response, separator and header settings, unit/channel, range and
rectifier configuration, firmware, accumulator epoch, and host monotonic
send/receive brackets. TIME contains internal commas, so splitting an
entire raw reply at each comma cannot identify fields safely when the
message separator is also a comma. Distinguish integrated-energy
no-data (+/-7777.77E+9) and scaling-error (+/-8888.88E+9) encodings from
real Wh before normalization. Inspect status and range evidence
independently; a clear endpoint status does not attest to the whole
interval or accumulator continuity.

Have the operator preserve independent evidence of actual start/stop
and verify progress in repeated raw replies. The manual describes 200 ms
processing/display cycles, possible processing delays and communication
overhead. These are not integration-window bounds. The query completion
time, elapsed whole-second field and programmed timer cannot substitute
for independent common-clock alignment with accepted traffic.

For an illustrative constant 8 W, dividing energy from 119.8 s by a
programmed 120 s instead of its actual duration yields 7.986667 W.
Opposite 0.2 s mismatches about 120 s in otherwise identical windows
produce an apparent 26.667 mW contrast. These invented mismatches are
not PW3335 characteristics or uncertainty bounds. Apply the
[coverage and provenance gates](pilot-meter-integration-provenance.md)
and the slot screen above; use only a verified actual export and
documented increment, not an assumed display precision.
