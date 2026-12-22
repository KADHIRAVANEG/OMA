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
