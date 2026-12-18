# Separate direction from a useful energy saving

Choose the smallest relevant saving before examining the pilot. Report a
strict direction and any predeclared practical requirements separately.
Do not treat lack of an established saving as proof of equivalence. First
verify [equivalent delivered service](paired-link-measurements.md) and a
common power boundary with adequate metrology. An unqualified pair is not
rescued by a large difference or by later pooling.

For reference interval R and candidate interval C, the conservative
candidate/reference ratio spans C.low/R.high through C.high/R.low.
Absolute savings span R.low−C.high through R.high−C.low in pJ per useful
bit. An inclusive threshold is established only when the pessimistic
corner meets it, excluded only when the optimistic corner fails it, and
otherwise unresolved. These are arithmetic envelopes, not confidence
intervals. Correlated uncertainties require justification before narrowing
them. If qualified delivered rates can differ, reporting lower joules per
useful bit is not the same as lower watts. A verified rate tolerance can
bound as-run watts, not predict a common-rate result.

## Replay the illustrative practical floor

```sh
PYTHONPATH=src python -m oma.energy_margin_io \
  docs/research/fixtures/pilot-practical-savings-synthetic.json
```

In block a, the candidate is strictly lower in energy per useful bit.
Its absolute saving is bounded at 3–9 pJ/bit, but the worst-case relative
saving is only 3%. The illustrative joint requirement of at least 3 pJ/bit
and at least 5% remains unresolved. Block b has the opposite direction.
The descriptive equal-block-weight mean saves 0.5–4 pJ/bit, yet excluding
block a flips the direction. Report both leave-one-out rows rather than
discarding the unfavorable block.

The example uses invented intervals and thresholds. This offline replay
assumes the supplied bounds for illustration; it does not establish
capture integrity, timing, a target worth using or hardware performance.
Only combine prespecified blocks with the same service and comparable
measurement boundaries, and keep the individual results. The mean of
per-block savings is not pooled total energy divided by pooled bits.
