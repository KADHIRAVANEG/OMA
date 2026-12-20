# Timing-gated Gigabit roster comparison

The fixed-roster power calculation and the two-leg window check have separate
inputs. To run both before reporting an energy experiment's power contrast,
use the opt-in timing-gated replay. It supplements the existing replay; the
standard roster and 32 Gb/s modeled benchmark are unchanged.

```sh
PYTHONPATH=src python -m oma.pilot_timed_roster_io docs/research/pilot-timed-roster-qualified-synthetic.json
PYTHONPATH=src python -m oma.pilot_timed_roster_io docs/research/pilot-timed-roster-rejected-synthetic.json
```

Every predeclared block appears in the result in roster order. Its observation
reports service qualification and timing independently. Timing uses ordered
reference/candidate capture IDs, a common declared clock epoch, and witnessed
endpoint bounds against the two distinct planned slots and separation. A
clock label is not synchronization, and slot admission is not evidence that a
device was settled. A second block cannot reuse an outcome's capture IDs.

Only observations with both matched service and qualified timing contribute to
the observed subset. The full measured roster is available only when all
planned blocks contribute a contrast. A conditional meter bound can replace a
missing contrast only for an otherwise admitted block. A retained meter leg
and separately declared missing-leg bound must identify the ordered service
captures and a shared power boundary and assumed duration. The duration must
be possible within both endpoint bounds. This only excludes contradictory
duration evidence: it does not establish meter alignment. Supply independent
meter/traffic alignment and service evidence before interpreting a real trial.

## Paired negative control

Both files declare the same delivered-service flags and candidate-minus-reference
power intervals for two blocks. With both timings qualified, the equal-weight
full roster is +30 to +85 mW. The control changes only the second candidate's
end witness to lie outside its declared slot. That block remains in the report
as matched service but rejected timing. The admitted subset is −70 to −50 mW
and the full roster is unavailable, not an inverted measured result. A fallback
meter envelope is not a substitute for missing or rejected time evidence.
All values here are invented. Neither replay qualifies hardware, measures
goodput, or tests the 32 Gb/s board case.
