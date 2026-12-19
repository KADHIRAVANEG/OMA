# What zero service interruptions in the pilot can establish

The bench may see no receiver service interruption even when it has too
few **independent observation units** to claim a small interruption
probability. Choose a unit such as one separately started, fixed-duration
episode at a qualified bidirectional profile. Predeclare the medium,
event definition, duration, exposure, full roster, target, and stopping
rule. Matching labels do not show independence. Consecutive slices of the
same warm run do not become independent by giving them new names; packet
counts inside a unit are not more trials. If common conditions make the
units dependent or heterogeneous, withhold this binomial inference.

Under independent and identically distributed Bernoulli units, the
probability of no events is `(1-p)^n`. At one-sided tail probability
`alpha`, invert that expression for the upper bound
`1-alpha^(1/n)`; see [Hanley and Lippman-Hand’s original zero-numerator example](https://jhanley.biostat.mcgill.ca/Reprints/If_Nothing_Goes_1983.pdf).
The tool tests the threshold with exact rational arithmetic and rounds
its displayed bound upward to a whole part per million. The metric is
the chance of at least one declared event per unit, not packet loss
probability, PHY BER, energy, proof of equal media, or a general failure
rate. The existing illustrative bit-error calculation remains separate.

At 95% one-sided confidence, three assumed independent, 600-second
episodes with zero events give an upper bound of **63.1597%** per
episode after conservative rounding. Reaching a 5% target needs **59**
such units with zero events; a 1% target needs **299**. These numbers do
not recommend running until success. A missing/truncated unit withholds
the bound rather than being silently dropped. If an event is observed,
use a prespecified method for nonzero counts, not this special case.

```sh
PYTHONPATH=src python -m oma.zero_event_io \
  docs/research/fixtures/zero-event-plan.json \
  docs/research/fixtures/zero-event-observations.json
```

The files are invented. Record the basis of any future independence
assumption and preserve the receiver observation horizon. Qualification
and exploratory comparison of both media are handled elsewhere.
