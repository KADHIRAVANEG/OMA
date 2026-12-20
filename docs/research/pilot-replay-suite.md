# Replay selected Gigabit pilot evidence checks

Run from the repository root with Python 3.12 or newer:

```sh
PYTHONPATH=src python -m oma.pilot_replay_suite docs/research/pilot-replay-suite.json
```

The manifest ties each synthetic input to specific output claims. It covers
a meter acquisition shorter than its update interval, unknown gap power, a missing comparison
block, and separate evidence for the surviving and missing meter legs.
The three previously published fixtures are not changed. The fourth fixture
subtracts the gap-envelope assumption while preserving the observed interval.

The runner reports expected and actual selected fields, missing or changed
keys, and totals. Rational endpoints remain numerator/denominator pairs.
Exit 0 means all listed claims match, 1 means at least one replay or claim
failed, and 2 indicates a malformed manifest or CLI error. Case names
are unique, fixture entries are basenames inside the sibling fixtures
directory, and only the named offline replays are supported. An assertion
about a null key does not pass if the key disappears.

A passing run verifies these four examples, not hardware, eligibility of
a bench observation, or every pilot case. It is not a substitute for the
paired Gigabit bench measurements or the separate hypothetical 32 Gb/s sweep.
