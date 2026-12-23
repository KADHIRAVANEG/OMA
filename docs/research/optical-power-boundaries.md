# Accounting boundaries in recent optical-switch research

This source review supports OMA's measurement methodology. It does not
supply numerical calibration for the frozen board-level matched-link model.
Co-packaged optics (CPO), linear pluggable optics (LPO) and DSP-based
pluggables are different optical architectures, not copper and fiber arms.

## Comparable nominal capacity is not comparable power scope

Alan F. Evans, [Journal of Lightwave Technology 44, 7158–7164
(2026)](https://opg.optica.org/jlt/abstract.cfm?uri=jlt-44-16-7158),
Tables III and IV, compares modeled switches at the same aggregate
nominal 102.4 Tb/s but with different port configurations: 128 × 800 Gb/s
and 64 × 1600 Gb/s. The publisher's tables were checked on
24 December 2026 (IST); the full paper's methods were not accessible.
The table values are modeled powers, not readings from two metered
endpoints at matched delivered payload rates.

For each configuration, calculate savings relative to the indicated
reference as 100 × (1 − CPO/reference). Compare the subtotal consisting
of optical transceivers and switch SerDes with the reported entire-switch
total. The last two columns are our conditional arithmetic, not results
reported or operationally demonstrated by the source.

| Configuration and reference | Savings within optics + SerDes | Savings of modeled switch | Minimum CPO/reference delivered-rate ratio for strictly lower energy/bit | Ratio for at least 10% lower energy/bit |
| --- | ---: | ---: | ---: | ---: |
| 128 × 800, LPO | 56.16% | 17.86% | > 0.821393 | ≥ 0.912659 |
| 128 × 800, DSP | 76.84% | 36.05% | > 0.639531 | ≥ 0.710590 |
| 64 × 1600, LPO | 59.05% | 15.88% | > 0.841222 | ≥ 0.934691 |
| 64 × 1600, DSP | 77.90% | 31.57% | > 0.684284 | ≥ 0.760316 |

Displayed thresholds are rounded; use exact ratios at the boundary.
Although the optic/SerDes relative savings increase in the second
configuration, the whole-switch percentage decreases. Other modeled
power terms, including cooling and supply losses, change. Thus a
percentage at one scope cannot simply be applied to a full system.

The conditional calculation uses positive powers P and useful delivery
rates G over the same service window. Let r = P_CPO/P_reference and
q = G_CPO/G_reference. Energy per delivered bit has ratio r/q.
Strict improvement requires q > r; an inclusive 10% saving requires
q ≥ r/0.9. For example, in a purely hypothetical stress test of the
128 × 800 LPO comparison, q = 0.80 would yield
(4093/4983)/0.80 ≈ 1.027, i.e. higher energy per delivered bit
despite lower modeled watts. This is not a measured delivered-rate
deficit or a reason to admit different service into OMA's comparison.
It holds modeled power fixed solely to expose the denominator effect;
actual watts may change with load.

Recompute the derived quantities using the Table III/IV subtotals and
totals, with exact rational arithmetic (no dependencies):

```python
from fractions import Fraction as F

for label, sub_cpo, sub_ref, total_cpo, total_ref in (
    ("III/LPO", 584, 1332, 4093, 4983),
    ("III/DSP", 584, 2522, 4093, 6400),
    ("IV/LPO", 430, 1050, 3910, 4648),
    ("IV/DSP", 430, 1946, 3910, 5714),
):
    r = F(total_cpo, total_ref)
    print(
        label,
        float(100 * (1 - F(sub_cpo, sub_ref))),
        float(100 * (1 - r)),
        str(r),
        str(r / F(9, 10)),
    )
```

The article's earlier-year link estimates are separate from these
switch-wide examples. Equal nominal port bandwidth is not a measurement
of useful delivered traffic, and the derived ratios are not statistical
confidence intervals.

## Independent experimental precedent and its limits

Amiralizadeh et al., [ECOC 2025, DOI 10.1109/ECOC66593.2025.11263202](https://doi.org/10.1109/ECOC66593.2025.11263202),
[author paper, Figure 1](https://ocp-all.groups.io/g/OCP-SROI/attachment/371/0/ECOC_2025_CPO_Final.pdf#page=2)
(indexed primary text checked 24 December 2026 IST), examines a 51.2 Tb/s
CPO platform. The optical-power comparison uses 120 optical engines and
240 laser sources drawn from 15 CPO systems at 40°C ambient, against
48 retimed dual-400 Gb/s FR4 modules from four vendors at 70°C module
case temperature. The authors report 65% lower optics consumption.
The thermal references differ; this is not equal-temperature, matched
whole-switch input energy per useful bit. Nor is the optical comparison
a copper link. The independently reported optical self-loopback study
(Figures 4–5) retained FEC telemetry over roughly 1.05 million aggregate
port-device hours without reported uncorrectable codewords; this does
not imply zero raw bit errors or establish useful payload delivery across
two independent endpoints.

## OMA implications

Use the proposed Gigabit pilot's common declared physical scope,
including both switch AC inputs, with equivalent delivered service and
the same measurement windows. Retain module diagnostics and linked-idle
baseline separately; do not infer total power from nominal optical
component efficiency or use a component-level percentage to subtract
unobserved endpoint consumption. If acquisition or service qualification
fails, withhold the paired ranking regardless of the power difference.
The [practical savings method](pilot-practical-savings.md) applies only
once matched service and adequate measured energy bounds exist.

The source comparisons motivate measuring at this boundary; they are
not transferred coefficients, validated board results, or protocol
compliance. Neither source establishes OMA's 32 Gb/s board hypothesis.
