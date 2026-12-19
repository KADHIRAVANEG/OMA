# Directional traffic can change modeled energy rankings

The baseline matched-link study applies one utilization to both directions
and reports total endpoint power. This separate sensitivity analysis asks
what that scalar loses if the two directions have different incremental
power. It does not replace the baseline or estimate actual hardware watts.

For each medium, let the fixed term include both provisioned endpoints and
any shared always-on resources exactly once. Power is
`P_fixed + u_AB × P_AB + u_BA × P_BA`. Directional increments are marginal
full-load terms, not stand-alone full-link power. Set the same assumed
useful ceiling per direction on both media. The denominator is the modeled
useful rate under the assumed service, not measured goodput. Idle has no
joules-per-useful-bit value. A service flag is an external assumption;
the model requires both directions qualified for the provisioned full-duplex
configuration even if one direction has no offered payload.

For fixed total load `s`, the feasible A-to-B load lies between
`max(0,s−1)` and `min(1,s)`. The B-to-A load is `s−u_AB`. At a given split
the independent coefficient bounds give exact marginal limits; the lower
and upper power differences are affine in the split. Evaluating the two
split endpoints therefore bounds every feasible mix, without a grid step.

| A→B / B→A load | Assumed useful total | Optical minus copper | Strict result |
| --- | --- | --- | --- |
| 75% / 25% | 28 Gb/s | +85 to +165 mW | Copper lower |
| 50% / 50% | 28 Gb/s | −40 to +40 mW | Unresolved |
| 25% / 75% | 28 Gb/s | −165 to −85 mW | Optical lower |

All three are invented cases. Allowing any mix at this same total widens
the difference to −290 to +290 mW. The equal-rate result does not depend
on measuring a difference in goodput. The model assumes affine additivity:
it omits clock transitions, queue coupling, saturation, thermal interactions,
and correlation between coefficient bounds. If endpoints really are
symmetric, redistributing a fixed total cannot change their affine
increment; the reversal demonstrates sensitivity, not inevitability.

Reproduce from the repository root with
`python -m oma.directional_mix docs/research/fixtures/directional-mix-hypothetical.json`.
The report includes the input digest and exact rational values.

Before fitting coefficients from power data, use the
[directional calibration screen](directional-calibration.md) to check the
matched duplex corner and a separately declared interior workload.
