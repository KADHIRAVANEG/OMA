# A same-medium reconnect screen before the pilot

Do the negative control without switching media. If disconnecting and
reconnecting the same medium could look like a useful change, the bench
isn't ready to support the comparison. Passing is a screen for the
observed setups and profiles only: it is not a guarantee of repeatability,
a media effect, or a statistical confidence statement about future runs.

## Before collecting power

1. Freeze the setup and metered boundary, medium and traffic profiles,
   settling minimum, control count per profile, and smallest useful
   **average-power** effect at comparable service. Choose an engineering
   ceiling for the absolute reconnect change, strictly smaller than that
   effect. Explain both choices. Do not pick the ceiling from the controls.
2. Schedule at least two distinct physical reconnects per medium/profile
   and keep linked idle plus a qualified loaded profile for each medium
   you intend to screen. Do not treat repeated samples in one window or
   multiple views of the same reconnect as repeat controls.
3. Check display resolution before committing bench time. When computing
   energy from four readings of a nearest-rounded cumulative display,
   0.01 Wh with two equal ten-minute windows allows a 120 mW difference
   error from rounding alone; this cannot support a 40 mW allowance.
   Longer windows address that term only. This is not applicable to a
   different logged-power instrument without establishing its behavior;
   [meter coverage and accuracy](pilot-meter-coverage.md) remain separate.
4. Record which physical link was disconnected and when it was confirmed
   back, not just that a same-medium reset label appeared. Keep the
   witnessed interval, timing bounds, actual service, accepted meter
   interval and every rejected attempt. Reusing the same physical
   reconnect for idle and load is fine if both have distinct observation
   windows; it cannot count twice within either profile.

See [NIST on repeated measurements of a check standard](https://itl.nist.gov/div898/handbook/mpc/section1/mpc122.htm)
for the distinction between repeated observations of a measurement system
and evidence about a test object. This proposed engineering screen is not
the NIST statistical method.

## Read the result

Bound the mean power of each window from its own energy and elapsed-time
interval. For after minus before, subtract opposite ends. If the signed
interval spans zero, the lower bound on the magnitude is zero. At or below
the allowance throughout is within budget; strictly above throughout
calls for bench rework; overlap leaves the result unresolved. Never average
a failed control away. An incomplete, unresolved or unusable set cannot
produce a pass. Keep all these labels and the largest observed lower and
upper magnitude in each profile.

The plan and observation hashes in the report establish which inputs were
used, not when the plan was registered or whether declarations are true.
Preserve them with the dated plan and raw evidence. If the setup is changed,
declare the change and start a new screen without erasing the failed one.

### Reproduce the synthetic decision

```sh
PYTHONPATH=src python -m oma.pilot_reconnect_io \
  docs/research/fixtures/pilot-reconnect-plan-synthetic.json \
  docs/research/fixtures/pilot-reconnect-observations-synthetic.json
```

In the invented fourth control, 800–801 J before and 803–805 J after
over separate 100 s windows give a +20 to +50 mW difference. The interval
straddles the 40 mW allowance, so the overall screen stays unresolved
despite three qualifying controls. The test suite also replays a known
failure and an exact upper-bound pass. No hardware supplied these numbers.

## Reconcile overlapping observation spans

Separate attempt exports can disagree about one physical history. For a
single setup and clock, the same event ID must describe the same interval
and resulting state. Distinct event IDs must not overlap in time; any
reported event intersecting an attempt's declared continuous observation
span must appear in that attempt's history. If the declarations conflict,
resolve the original event records rather than inventing new IDs or
counting the same reconnect twice. A common identified event may still
support separate idle and loaded observations with nonoverlapping
measurement windows.

A regression control uses four distinct 100 µs loaded observation windows:
one before/after pair at [0,100) and [240,340), the other at [100,200) and
[340,440). Their complete observation spans [0,340) and [100,440)
respectively claim two differently named same-medium reconnects,
[205,215) and [206,216). Both isolated attempts appear to meet the
settling and power budget. Along with two valid idle controls they
previously produced `screen_pass`, even though these overlapping event
witnesses cannot establish two independent physical reconnects.
The combined audit now refuses that contradiction. Even two disjoint
events must not be omitted from overlapping complete logs; if both
events actually occurred, include both and let the single-reconnect
gate withhold the attempt where appropriate.

This is an invented software regression, not a physical finding.
The consistency check cannot prove the history is complete or authenticate
timestamps. It prevents contradictory declarations from making a
negative control appear more replicated than its supplied evidence.

Replay the same counterexample scaled to 100-second windows and 8 W
exact illustrative means against the existing synthetic plan:

```sh
PYTHONPATH=src python -m oma.pilot_reconnect_io \
  docs/research/fixtures/pilot-reconnect-plan-synthetic.json \
  docs/research/fixtures/pilot-reconnect-overlapping-witness-synthetic.json
```

On the preceding implementation the CLI returned `screen_pass`; now
it exits 2 with a conflicting-transition message and emits no passing
report. The original unresolved fixture is unchanged.
