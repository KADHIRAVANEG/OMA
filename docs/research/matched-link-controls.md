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

## Same absolute difference, different practical saving

The endpoint boundary matters even for a resource that consumes the same
constant power in both implementations. If the frozen comparison is extended
to include an additional common load C watts at both ends combined, the
absolute optical-minus-copper difference and the strict sign regions do not
change. But the denominator of a percentage saving increases. This is a
separate hypothetical boundary sensitivity, not an estimate of host power
or a proposed change to the original model.

At 15 cm the worst relative optical saving at positive matched load u is
attained at the optical upper power and copper lower power endpoints. To
establish an illustrative 10% saving throughout the input box requires

`0.38 + 0.40u + C <= 0.90 * (0.16 + 0.80u + C)`.

Equivalently, u must be at least 0.7375 + 0.3125 C, with C in watts.
The upper-power difference remains 0.22 - 0.40u W. The threshold is
inclusive, unlike the strict sign test; no zero-traffic comparison is
implied. The full-load bounds for the common overhead are:

| Additional common load (W) | Minimum utilization for 10% guaranteed saving | Worst full-load saving |
| --- | --- | --- |
| 0 | 73.75% | 18.75% |
| 0.40 | 86.25% | 13.24% |
| 0.84 | 100% | 10.00% |
| 0.85 | Not attainable in [0,1] | 9.94% |

All four rows still have a strict optical power advantage at full load,
subject to the original loss gates. The precise common load could include
unchanged electronics only if they were excluded from the original boundary
and their additional power really were identical under the matched load.
Do not subtract a measured host baseline or cancel a shared resource without
establishing that accounting; active-state dependencies, conversion loss or
unequal delivered rates can invalidate the arithmetic. At 35 cm the same
additional common load does not repair the uncertain copper loss gate.
The 10% requirement is an illustration, not a measured or agreed deployment
threshold. No extra power has been measured and no hardware conclusion follows.

Replay the exact endpoint arithmetic, threshold boundary and shifted model
using `pytest -q tests/test_matched_link_shared_overhead.py`. The original
20-case input and output are unchanged.
