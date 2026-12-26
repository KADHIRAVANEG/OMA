# Assumptions register

All six example scenarios classify **every numeric input, topology and traffic
value** as `hypothetical_exploration`, including zero and inactive parameters.
No parameter is a hardware measurement or literature-calibrated default. The YAML
files are the authoritative value register; each export includes their parameters
and file-level provenance. Published inputs require an explicit source in the
scenario provenance; finer per-parameter calibrated metadata is future work.

| Assumption | Consequence / verification needed |
|---|---|
| Constant group index ≥1 | No dispersion; measure group delay over wavelength/temperature |
| Electrical attenuation power law | Approximation at configured frequency, not PCB EM analysis |
| Constant optical loss per meter plus fixed/coupling loss | Bend/crossing losses must be supplied in fixed loss; measure them |
| Loss budget externally supplied | Binary feasibility gate; not a BER predictor |
| BER independent per bit and packet | No burst errors or FEC gain; characterize real error distribution |
| Unlimited retries with fixed failed-attempt overhead | No retry limit, timeout distribution or ACK channel capacity |
| Provisioned power during outages | No outage-specific power-down savings |
| Active/idle linear duty-cycle power | Does not include wake-up, rail or thermal transients |
| Laser fixed electrical input power | No wall-plug/sensitivity feedback; tuning power must be included explicitly |
| Channels are electrical lanes or optical wavelengths | Per-channel rate is encoded bit/s, not necessarily baud |
| Graph edges share aggregate bidirectional capacity | No full-duplex independent capacity, queue scheduling or topology-wide power aggregation |
| Shared medium has finite global capacity | Uniform overload scaling; switching delay charged per intermediate hop |

No optical outcome is forced. Break-even holds raw bandwidth, packet size,
utilization, framing efficiency, BER and availability constant; physical losses,
SI efficiency, power and converters retain configured differences. No universal
optical advantage follows from these hypotheses. CPU-memory timing remains open.

### Scenario input integrity

The legacy YAML scenario loader refuses duplicate mapping keys at every level
and YAML merge keys. Previously, two `loss_budget_db` fields could silently
select the last value: a hypothetical zero budget followed by 10 dB loaded as
10 dB rather than flagging the contradictory assumption. The same ambiguity
applied to the provenance classification, link IDs, and flow demands.
Quoted and unquoted spellings of the same key are also duplicates.
Declare each assumption once; correct the source file and rerun rather than
guessing which value was intended. This protects input interpretation, not the
validity or physical provenance of a parameter. The separately frozen matched
link JSON benchmark is unchanged.

Scalar input types matter as well. For example, an unquoted YAML
`demand_bps: on` previously became boolean true and delivered a modeled
1 bit/s, while `off` became false and delivered zero. Rates must be actual
finite nonnegative numbers (including legitimate numeric zero and one),
not booleans or quoted strings. Genuine boolean parameters such as `failed`
retain their meaning. A rationale and any required published-reference source
must be nonblank text; truthy numbers, objects or booleans are not citations.
These checks do not certify that a human-supplied citation is accurate.
