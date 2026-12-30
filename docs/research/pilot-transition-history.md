# Audit physical transition history before comparing pilot power

The timing rule in [pilot timing](pilot-timing.md) can balance shared time
drift even when the physical states that preceded each window differ.
Do not infer the previous physical medium from the previous accepted row.
A rejected run can still change the link or trigger a reset.

Record activity on the same clock as the accepted-window CSV. Keep a separate
operator event CSV with header `event_id,start_us,end_us,after`. Log the
actual switch, same-medium reset, or gap in known state, not just the planned
sequence. Use `copper`, `fiber` or `unknown` for the state after the event.
Retain failed/rejected attempt identifiers in the notebook, and link their
physical events to the event IDs. Do not log traffic starts as physical resets
unless they actually disturb the link. Overlap with a window is reported as a
disruption. Reported time since an event is measured from its **end**.

Record the continuously observed span, initial state, independent settling
minimum for each medium and any uncertainty in the clock. If coverage is
unknown, mark it unknown. A declared span checks the input boundaries, not
whether all real events were captured. An unchanged row can still carry a
transient from an earlier event. An initial medium alone does not establish
how long it had settled.

## Replay a synthetic rejected-attempt witness

```sh
PYTHONPATH=src python -m oma.pilot_history_io \
  docs/research/fixtures/pilot-history-windows-synthetic.csv \
  docs/research/fixtures/pilot-history-events-synthetic.csv --initial copper \
  --observed-start-us -60000000 --observed-end-us 4260000000
```

Both media have equal first and second time moments. With initially settled
copper and no rejected attempt, there are three next accepted windows after
a switch for fiber and two for copper. An illustrative +160 mW contribution
only to each of those windows adds +40 mW to the difference of the two means.
The logged rejected copper attempt and return to fiber make those counts four
and two, adding +80 mW instead without changing the accepted window times.

That arithmetic is a synthetic witness, not measured bias, a settling
recommendation, or a correction. Neither equal counts nor a passed minimum
proves the absence of carryover. Retain all observations and decide before
data collection how incomplete or disturbed blocks will be handled.

## Balanced switch counts can still conceal directional residuals

Consider a long-settled power contrast rather than the deliberate
history-mixture estimand. A witnessed fiber conditioning state followed
by copper-fiber-fiber-copper / fiber-copper-copper-fiber supplies four
accepted windows per medium, three after a real medium switch and one
uninterrupted hold for each. For equal two-minute windows starting at
minutes 0, 10, ..., 70, each arm has the same mean time (36 minutes)
and mean squared time (5464/3 minutes squared). Both common linear
and quadratic drift terms cancel. Yet the post-switch residual may be
specific to the direction of the change.

The [ICH E9 statistical principles, section 3.2.2](https://www.ema.europa.eu/en/documents/scientific-guideline/ich-e-9-statistical-principles-clinical-trials-step-5_en.pdf#page=14)
identify unequal residual effects as a source of bias in additive
crossover models. This is a methodological analogy, not a transfer of
clinical parameters or a claim about the candidate switches.

| Synthetic medium | Settled power (mW) | Number switched / held | Extra mean residual in switched windows (mW) | Observed mean (mW) |
| --- | ---: | ---: | ---: | ---: |
| Copper | 8000 | 3 / 1 | 0 | 8000 |
| Fiber | 7980 | 3 / 1 | 40 | 8010 |

The common chronology and switch counts balance, but the
copper-to-fiber residual contributes 30 mW to the fiber-minus-copper contrast.
An underlying -20 mW difference can read +10 mW. The 40 mW residue is
an illustrative mean across an accepted window, not an instantaneous
switch transient or a measured decay. A same-medium shakedown alone
does not bound a residue specific to cross-medium switching.

For a predeclared long-settled power comparison, let each observed
window power be its settled value plus a post-transition residual
bounded by an independently supported interval [l, u], in mW.
The additive bias in the difference of equal-weight medium means
is contained in

    [mean_F(l) - mean_C(u), mean_F(u) - mean_C(l)].

Subtract its upper endpoint from the observed difference to obtain
the lower bound on the settled contrast, and subtract its lower
endpoint for the upper bound. Unknown residuals must not be
substituted with zero. This interval is conditional on the stated
additive model and valid per-window bounds, not a confidence interval
or a claim that every endpoint combination is achievable. If the
media have different delivered rates, this watts worksheet cannot
be reused as an energy-per-bit bound without the rate weights.

For the constructed example, suppose the three copper-to-fiber
residuals are in [0, 40] mW and the remaining five residuals are zero.
Then the additional bias is in [0, 30] mW; the observed +10 mW implies
only a settled contrast in [-20, +10] mW. The ordering is unresolved.
These hypothetical bounds are not established by a successful
same-medium reconnect check, equal counts or balanced timestamps.
When actual crossover testing is authorized, distinguish the two
directions of switching when retaining independent settling evidence,
and predeclare how that evidence will bound the mean residual over
each accepted window. Keep the term separate from meter uncertainty
and shared time drift without double-counting overlapping errors.
No change to the first same-medium shakedown, physical data or
accepted energy result follows from this arithmetic.

## Declare the history estimand before collecting data

Use the eventual experiment to answer one explicit question:
a long-settled contrast, a contrast under a declared mixture
of predecessor states, or a saving that must hold separately
after each history. These are not interchangeable. A change in
medium is also not the same operation as a same-medium reset
or an uninterrupted hold; record that distinction and elapsed
settling even when predecessor/current labels are the same.

The separate exact helper `oma.pilot_history_estimands` makes
a deliberately narrow event-conditioned comparison. For each
accepted window it requires exactly one newly completed, known
reset or switch, a declared observed span and supplied minimum
settling, qualified service and exact positive loaded energy and
unique delivered bits. Unknown/disrupted or held windows and
intervening changes cannot be silently labeled as transitions.
All four predecessor/current edge counts must be equal and
nonzero for the equal-history mixture. It reports equally
weighted per-window E/B (not pooled sum(E)/sum(B)) for both
media and for each predecessor subset, actual time-moment
differences and delivered-rate weighted drift factors. This
helper does not certify raw captures, independently verify
service, establish a settling threshold or bound unreported
measurement error.

A compact synthetic diagnostic consists of witnessed C then
CFFC, and witnessed F then FCCF. The first of the five symbols
is a declared initial conditioning state, not an accepted
measurement. Within each four-window block record a fresh
same-medium reset or switch before each window. Each of CC,
CF, FC and FF occurs once. Suppose equal delivered counts and
window duration, with these invented constant powers:

| Witnessed predecessor | Copper mW | Fiber mW | Fiber saving |
|---|---:|---:|---:|
| Copper | 10000 | 7000 | 30% |
| Fiber | 8000 | 8500 | -6.25% |
| Equal history mixture | 9000 | 7750 | 13.889% |

The mixture passes an illustrative 10% screen, while the
requirement to save 10% after either predecessor fails.
The arithmetic describes that explicit mixture only;
it does not establish a history-independent or steady-state
effect. Use measured E/B rather than mean watts if duration
or useful counts differ.

There is also a timing trap. In equally spaced zero-based
slots across these two synthetic blocks, the overall mean
slot index is 1.5 for both media. The means by edge are
CC=1, CF=2, FC=2, FF=1. If true power is identical and a
shared +100 mW per slot disturbance exists, the overall
difference is zero but the apparent fiber-minus-copper
difference is +100 mW after copper and -100 mW after fiber.
Opposite subgroup signs alone do not establish carryover.
Inspect actual subgroup timing/energy factors instead of
assuming the overall balance applies to every subset.
[NIST's drift precedent](https://www.itl.nist.gov/div898/handbook/mpc/section3/mpc3312.htm)
relies on equal spacing and common linear drift; the real
operator events and accepted intervals remain essential.

If a later study needs the additional diagnostic for shared
slot-shaped drift, add independently conditioned CFFCC and
FCCFF (initial symbols included). Across the four blocks each
edge occurs in each of the four slots once. This cancels a
common slot-dependent additive disturbance under equal slot
measurement weights and service; it does not cancel changing
block-specific drift, arbitrary unequal actual times or
longer thermal memory. At 10 minutes/window it needs 160
minutes of accepted acquisition plus conditioning. It is not
a sample-size prescription or an expansion of the first
same-medium repeatability test.

Reproduce independent synthetic cases:

```sh
pytest -q tests/test_pilot_history_estimands.py
```

The first physical step remains the supervised same-medium
repeatability screen. No hardware observations, corrected
power claims or new manuscript results follow from this fixture.
