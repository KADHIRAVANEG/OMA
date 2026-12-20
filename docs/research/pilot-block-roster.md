# Keep missing Gigabit pilot blocks in the analysis denominator

This method concerns the equal-weight mean of predeclared block-by-block
**candidate minus reference** average power differences, in microwatts. It
does not estimate energy per delivered bit, an interruption probability,
or a board-level optical advantage. Each block is one comparison unit;
datagrams and subwindows are not extra blocks.

Before data collection, record the roster, both-leg measurement scope, time
ranges on one common clock, directional service targets and externally
justified fallback envelopes if any. Keep eligible captures and deviations
even when there is no usable contrast. The replay checks roster membership,
timing overlap between planned blocks, and capture-ID reuse. It does not
independently authenticate captures, verify actual timestamps, check delivered
traffic, or prove when plans were frozen. The matched-service decision must
already account for both legs and the intended comparison.

| Outcome | Complete-case result | Full-roster handling |
| --- | --- | --- |
| Matched service and qualified meter contrast | Include | Measured interval |
| Matched service, no usable meter contrast | Exclude and report ID | Conditional only with a separate same-endpoint envelope |
| Failed, unknown, or absent service evidence | Exclude and report reason | Withhold; do not assign hypothetical power savings |

For a roster of N predeclared blocks, add the low endpoints for the lower
bound and high endpoints for the upper bound; divide each by N. This is
rectangular sensitivity, not a confidence interval. The complete-case estimate
divides only by the number measured and is explicitly descriptive. With
m measured blocks and g eligible meter-missing blocks, the mean missing
contrast needed to tie is the interval obtained by multiplying the measured
mean by -m/g (and reversing endpoints). It neither imputes missing values
nor proves any particular missingness mechanism. Strict ordering requires
the entire interval to be above or below zero.

Run the invented example from the repository root:

```sh
PYTHONPATH=src python -m oma.pilot_block_roster_io docs/research/fixtures/pilot-block-roster-synthetic.json
```

Two observed blocks are -60 and -40 mW (candidate appears 50 mW lower).
The third block met service but lacks meter data. A missing contrast of
+100 mW would tie. Under the invented +130 to +220 mW envelope, the three-block
mean is +10 to +40 mW and favors the reference instead. Remove the envelope
and the full-roster contrast is unknown. The reversal is a counterexample,
not a result from a meter, OMA hardware, or the main model.

## When one meter leg survives

A missing block contrast does not necessarily imply that both meter records
were lost. If **both service legs already qualified**, keep the valid meter
record and its capture ID. Only use an absolute bound for the other leg if
it was independently justified and predeclared for that exact block, arm,
electrical plane, service profile and accepted duration. Capture IDs must
be ordered reference then candidate. The optional lineage replay keeps the
meter record, the fallback source and both intervals visible. It checks
identity alignment and duplicated evidence, not the truth or declaration
date of the sources. A generic vendor rating or the other leg's reading
does not qualify as a replacement.

For reference [Rlo,Rhi] and candidate [Clo,Chi], the candidate-minus-reference
contrast is [Clo−Rhi,Chi−Rlo]. This does not assume cancellation of meter
calibration. The missing leg remains hypothetical; the complete-case
estimate is unchanged and no full-roster measured mean is inferred.

```sh
PYTHONPATH=src python -m oma.pilot_block_roster_io \
  docs/research/fixtures/pilot-meter-leg-lineage-synthetic.json
```

The invented retained reference is [8.00,8.02] W; the predeclared candidate
envelope is [8.15,8.22] W. The conditional contrast is +130 to +220 mW and
the conditional roster result remains +10 to +40 mW. This is the same
counterexample as above with explicit operand provenance, not a second
experiment or an observed advantage.
