# Matched-link counterfactual controls

The [matched-link benchmark](matched-link.md) uses assumed power and loss
ranges. This check asks whether a reported change comes from the power
envelope or from the loss-budget gate. It does not estimate either medium's
hardware performance.

From the repository root, run the three variants without installing the
package:

```sh
report=$(mktemp)
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link_controls \
  benchmarks/matched-link-hypothetical.json > "$report"
python3 -m json.tool "$report"
```

The JSON contains the full baseline assumptions, old and new values of each
perturbed input, and one row per distance and offered utilization in each
variant. Each control starts from the same baseline, not from the preceding
variant. Null means the relevant result was withheld, not zero. In particular,
an idle row can describe a strict-advantage **domain** over hypothetical
positive utilization, but idle itself never yields a per-bit comparison.

## Expected checks for the bundled benchmark

| Variant | Sampled distances where both media pass (m) | Strict optical power advantage at 0.15 m | Optical minus copper power at 0.15 m and full load (W) |
| --- | --- | --- | --- |
| Baseline | 0.05, 0.15, 0.25 | `0.55 < u ≤ 1` | `[-0.52, -0.18]` |
| Optical idle bounds +0.18 W | 0.05, 0.15, 0.25 | None | `[-0.34, 0]` |
| Copper fixed-loss bounds +3 dB | 0.05, 0.15 | `0.55 < u ≤ 1` | `[-0.52, -0.18]` |

At 0.15 m both media pass under all three variants. In the baseline, the
upper bound on optical-minus-copper power is `0.22 − 0.40u` W. Adding 0.18 W
to the *total* optical endpoint idle interval changes that bound to
`0.40 − 0.40u` W. At full utilization this only touches zero; it is not a
strict optical advantage or a tie across the entire interval. The common
positive modeled useful rate means the power ranking is also the modeled
energy-per-useful-bit ranking where comparison is permitted.

Adding 3 dB to both bounds of the copper fixed-loss **interval** instead changes
the worst-case copper margin to `17 − (6.5 + 52d)` dB, with `d` in metres.
For example, the baseline margin at 0.25 m is +0.5 dB; the new lower margin
is −2.5 dB, and the upper margin remains positive. The comparison is therefore
withheld there; it does not turn into a copper or optical win. The power
formula at 0.15 m is unchanged. These perturbations are arithmetic controls,
not estimates of extra hardware power or channel loss. The sampled distances
in the table do not establish a physical reach limit.
