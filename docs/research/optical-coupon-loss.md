# Separate waveguide loss from fixture mismatch

Use a dedicated length comparison before turning a later board-level optical
loss test into a per-length model input. This replay does not calibrate the
32 Gb/s model or add a requirement to the Gigabit switch pilot.

```sh
PYTHONPATH=src python -m oma.optical_coupon_io docs/research/optical-coupon-loss-synthetic.json
```

Use the same propagation regime, wavelength, launch, collection and named
reference planes. Preserve raw traces, geometry and bends, connector/remate
records and the actual reference. The replay compares those declared labels;
it cannot establish their provenance. A single path can give a direct
end-to-end loss, not a propagation slope. Repeated remates can help bound
repeatability but do not alone bound a fixed difference between coupons.

For each coupon, bound both physical length and observed loss. Treat the
long-minus-short coupling difference as a separate signed interval tied to
the ordered traces. State which effects it covers. A bound should not double
count errors already in the loss readings; it also must not silently assume
an unknown coupling difference cancels. An explicit zero interval needs an
external justification. Divide the signed propagation contrast by the
strictly positive spacing interval, using all four corners. Bounding this
rectangle does not assume statistical independence or specify a probability.

## Invented example

The 50 mm and 150 mm paths give nominal readings 1.20 and 1.50 dB.
With ±0.10 dB reading bounds and a separate ±0.15 dB coupling difference,
the apparent 0.030 dB/cm slope admits −0.005 to +0.065 dB/cm. Under an
independently justified nonnegative attenuation model, intersect at zero;
that does not exclude zero. A fully negative interval would contradict that
model rather than prove gain. The fixture also describes a planned spacing
screen: under the same error budget, a 0.02 dB/cm slope half-width requires
at least 175 mm separation. This only applies if the same propagation regime
and comparable geometry can be preserved with that spacing.

A predesignated intermediate coupon can challenge a constant slope. The CLI
compares its observed loss to endpoint interpolation after bounding coupling
differences relative to the short coupon. It forms the residual directly
so the shared short reading contributes only once. The holdout diagnostic
requires exact lengths as supplied; it returns unavailable for uncertain
locations in this version. The example's invented residual is 0.275–0.925 dB,
outside the specified ±0.10 dB agreement limit. This does not identify the
cause, exclude other models, or validate a technology. A comparison within
tolerance at one position is not evidence for all lengths.

See [IEC 62496-2:2017's scope](https://webstore.iec.ch/en/publication/32157)
and [Pitwon et al., sections 3–4](https://www.mdpi.com/2076-3417/7/9/940)
for optical-board measurement and fixture examples. Loss, receiver acceptance,
and error-qualified delivered service are separate checks. No hardware,
calibration coefficient, or procurement is represented here.

## Later durability control: measure handling as well as stress

[Xu et al.](https://doi.org/10.1109/JLT.2018.2847461) report optical-loss
checks under separate aging and reflow conditions for their polymer
waveguides. That motivates separate controls; their results do not
transfer to an OMA coupon or establish that an OMA link still works.

For a later experiment, preassign comparable coupons from the same lot
to treatment and handling control. Measure both before and after at the
same reference planes, wavelength, launch and collection settings.
Use the same handling, measurement schedule and remate procedure, but
do not expose the control to the treatment. Record geometry, trace IDs,
stress and handling history, and the actual order and timestamps.
Preserve the individual changes; the control is not assumed stable.

Compute the treated after-minus-before loss change **minus** the control's
after-minus-before change. For bounded readings, subtract the largest
control change from the smallest treated change for the lower end,
and the smallest from the largest for the upper end. With invented
changes of 0.30 ±0.04 dB and 0.25 ±0.04 dB, the contrast is
[−0.03, +0.13] dB. The apparent 0.05 dB excess is unresolved against
zero. State a practical excess-loss allowance before collecting data;
only an interval entirely above it establishes exceedance on this
comparison. If comparable handling cannot be established, report the
individual changes without the adjusted judgment.

Run the synthetic checks with
`python -m pytest -q tests/test_coupon_handling_control.py`.
A single pair is a fixture-level comparison, not a reliability
estimate, a way to separate propagation from coupler drift, or proof
of high-speed error performance. Nor is this a prerequisite for the
Gigabit switch pilot. No coupon, stress exposure, or switch was tested.

## Independently vary path length and bend geometry

[Evertz et al. (2024), §2.2](https://doi.org/10.1088/2058-8585/ad5c7b)
used sequential cutback on fabricated guides to distinguish attenuation
associated with length from end-quality offset. [Papakonstantinou et al.
(2007), author abstract](https://pubmed.ncbi.nlm.nih.gov/19532290/)
([DOI](https://doi.org/10.1364/OE.15.000669)) characterized bends and
separated transition, radiation and propagation effects for their particular
geometry. This motivates a design constraint, not transferring their
loss coefficients to OMA.

A length-only fit can be misleading even with exact readings and fixed
coupling. For an explicitly synthetic route family, let its loss in dB
be 2 + 0.08 L + 0.60 N, where L is the actual path length in cm and N is
the number of identical bend blocks. A bend block here denotes a fixed
geometry including its transitions, not an arbitrary count of corners.

| Actual length (cm) | Bend blocks | Invented loss (dB) |
| --- | --- | --- |
| 5 | 0 | 2.40 |
| 15 | 1 | 3.80 |
| 25 | 2 | 5.20 |

The length-only relation 1.70 + 0.14 L fits every row perfectly, including
the intermediate holdout; it overstates the toy propagation slope by 75%.
Every additional route satisfying N = (L - 5) / 10 has the same ambiguity:
length and bend count give linearly dependent design columns. The existing
coupon replay accepts the declared same-regime labels and exact zero coupling
difference in this constructed example; it cannot know the reported routes
have different geometry. On an untested straight 15 cm path the two
models predict 3.20 and 3.80 dB respectively.

Predeclare crossed lengths and bend geometry rather than fitting only that
diagonal. For the same toy, a four-cell design gives:

| Actual path length (cm) | Straight (dB) | One fixed bend block (dB) |
| --- | --- | --- |
| 5 | 2.40 | 3.00 |
| 15 | 3.20 | 3.80 |

The two within-geometry length contrasts each give 0.08 dB/cm. Same-length
bent-minus-straight contrasts each give 0.60 dB under the common-coupling
assumption. The difference of these two contrasts is zero. Changing only
the long bent cell to 4.10 dB yields a +0.30 dB interaction. With invented
deterministic ±0.05 dB reading bounds for each of the four cells, the
interaction is bounded by +0.10 to +0.50 dB (not a confidence interval).
A single additive bend term cannot reproduce this altered toy. A zero
interaction in one design does not imply all bends have constant loss.

Implement a crossed design only where both actual lengths and fixed shape
blocks are physically achievable. Preserve actual length, bend radius,
transitions, propagation regime and trace identity, and independently
bound fixed coupling differences rather than assuming cancellation. Control
wavelength, launch, collection, reference planes, substrate and end
treatment; repeat matched connections and paths with recorded lots/order.
If geometry or coupling cannot be separated, report total-route loss
and withhold the independent coefficient claims. No OMA coupon was fabricated
or measured, and no change to the frozen model follows from this control.

Replay the existing slope/holdout counterexample and exact crossed arithmetic
with `python -m pytest -q tests/test_coupon_geometry_control.py`.

## Manufacturing and stress evidence: preserve the measured specimen

The following primary reports establish why a material name or visual
inspection is not enough to qualify a production optical PCB.

- [Kim et al., Optics Express 16 (2008), 16798-16805](https://doi.org/10.1364/oe.16.016798)
  ([author abstract](https://pubmed.ncbi.nlm.nih.gov/18852788/)): the tested
  UV-cured epoxy guide survived one hour at 200 C without reported physical
  damage, but the 850 nm cutback coefficient rose from 0.16
  to 0.26 dB/cm. For a hypothetical 10 cm path at those coefficients the
  propagation-only term would rise by 1 dB (62.5%); this is calculated,
  not a measurement of a 10 cm OMA path or of coupling.
- [John et al., JLT 33(4), 814-819 (2015), author abstract](https://opg.optica.org/jlt/abstract.cfm?uri=jlt-33-4-814):
  the tested silicone system included eight 1.2 m spirals within a
  six-layer PCB process and solder-bath exposure at 288 C. They report
  less than 3% loss variation across fabrication and a final normalized
  value of 0.052 +/- 0.002 dB/cm. The abstract does not establish a
  universal production tolerance for other materials and geometries.
- [Shen et al., Polymer Waveguides for Co-Packaged Optics, Fig. 3 and Sec. IV](https://www.ttm.com/sites/default/files/documents/Polymer-Waveguides-for-Co-Packaged-Optics.pdf#page=3):
  the 850 nm Type A multimode wafer cutback used 4-10 cm lengths, with
  fitted 0.088 dB/cm slope and approximately 0.33 dB intercept under
  index-matched laboratory coupling. The reflow (10 cycles) and
  humidity/temperature (1000 h, 85 C/85% RH) results instead refer to
  single-mode CYCLOTENE 6505 at 1310 nm; Type A reliability work was
  ongoing. Do not combine the Type A loss slope with the other material's
  reliability percentage or infer a production connector loss.
- [Immonen et al., Microelectronics Reliability 47 (2007), 363-371](https://doi.org/10.1016/j.microrel.2006.02.020)
  (author abstract): among the studied constructions, optical surface
  build-up was more vulnerable to thermal shock than an embedded layer;
  a buffer layer improved stability. A change of layer location is
  therefore a distinct construction, not merely another sample label.

For a later specimen-level test, preserve lot, structure, actual path
length, wavelength, end-treatment, reference planes and stress history.
Assess irreversible stress change and operating-temperature loss separately.
The same specimen must have compatible before/after length bounds. An
absolute-loss treated/control contrast also requires a common admissible
length across the four observations. Overlap does not establish actual
geometry equivalence; comparable handling remains an independent gate.
Cutback is deliberately destructive length variation and is a separate
experiment, rather than an after-stress observation of a fixed path.

A synthetic regression: a 100 mm treated route with 3.0 dB initial loss
and a 50 mm after-route at 2.9 dB would previously be reported within a
zero excess allowance against an unchanged 100 mm control at 3.0 dB.
It now rejects the inconsistent specimen history. Under unchanged path
geometry, a positive material loss change could have been masked by
shortening. The comparison also withholds a verdict if each specimen's
own intervals overlap but there is no common length across both. This is
an evidence-consistency screen, not a calibration or reliability verdict.
No OMA material, thermal exposure, sample or operating result was acquired.
