# Later copper-channel intake: check the signed through response

This optional four-port control is for later board-level work, not the
managed-switch Gigabit pilot. A known-through fixture can check that a declared
physical polarity map produces the expected signed response before interpreting
a board channel. Even a match does not independently prove that map, establish
VNA calibration, qualify a DUT or predict BER, eye compliance, latency or power.

- Save the original complex single-ended data, output/incident indexing, checked
  near/far conductor order, reference impedances, port/photo sketch, fixture and
  calibrated/de-embedded reference planes. This implementation is limited to
  equal **real** single-ended reference impedances, not renormalization.
- The orthonormal differential test uses `(+1,−1)/sqrt(2)`; common mode uses
  `(+1,+1)/sqrt(2)`. The 1/2 factor combines these transformations. Preserve
  differential transmission, differential reflection and differential-to-common
  conversion as distinct quantities; no magnitude-only substitution.
- Declare an independent expected through phasor and tolerance at every chosen
  frequency in the same fixture/planes. Allow expected insertion loss and phase
  delay; don't require ideal +1 for a physical through. A tolerance cannot
  admit a zero through. Check the complex error in a closed disk. Keep absent
  points visible; do not interpolate over missing controls. This is a control
  of supplied declarations and numbers, not independent proof of provenance.
- [Steer, §§2.3–2.4](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_III_-_Networks_%28Steer%29/02%3A_Chapter_2/2.4%3A_Generalized_Scattering_Parameters)
  describes the normalized scattering framework.
  [Keysight's balanced measurement guide](https://helpfiles.keysight.com/csg/NA520xA/S1_Settings/Balanced_Measurements.htm)
  shows that assignment to physical pairs is selectable.
  [Touchstone 2.0, pp. 20–22](https://ibis.org/touchstone_ver2.0/touchstone_ver2_0.pdf#page=20)
  describes mixed-mode matrix ordering, which is not a substitute for an
  observed connector map. A file extension cannot specify the pair or polarity.
  The replay is not a Touchstone reader.

```sh
PYTHONPATH=src python -m oma.copper_through_io docs/research/copper-through-synthetic.json
```

The fixture uses integer real/imaginary parts in parts per million of unity
complex amplitude. Results keep exact numerator and denominator at that scale.
At the first frequency the same invented two-path matrix gives +1 in the
declared order, 0 for cross-pairs, and −1 for reversed far polarity. The
negative result has unchanged magnitude but differs in phase. Zero from the
wrong map is not measured attenuation. The second synthetic point includes a
nonzero phase and loss; the third is deliberately missing. These are software
controls, not measurements, an electrical-versus-optical link comparison,
or evidence about OMA hardware.

## Coherent excitation is a different necessary control

A good signed differential through and individually plausible port powers
do not imply a physically passive matrix. [Steer §2.3.6](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_III_-_Networks_(Steer)/02%253A_Chapter_2/2.3%253A_Scattering_Parameters#Properties_of_a_Two-Port_in_Terms_of_S_Parameters)
relates passivity to outgoing versus incident power. With common real
reference impedances and power-normalized complex waves, consider a
simultaneous incident vector a. An actual passive matrix must satisfy
norm(S a) <= norm(a) for every a, not only single excited ports.
This is restricted to a passive channel; do not apply it to a powered
driver/receiver or a matrix with unknown or unequal reference impedances.

For example, an invented reciprocal four-port has zero reflection blocks
and both forward/reverse transmission blocks equal to:

```text
0.8  0.4
0.4  0.8
```

Each single measured column has squared norm 0.8. The near-to-far signed
differential response is +0.4 and passes a reference expecting +0.4.
Yet exciting both near inputs in phase produces 1.2 on both far outputs:
total outgoing/input power ratio is 1.44. These are mutually inconsistent
with the passive assumption, despite all four single-port checks and the
signed through check agreeing. No actual channel is implicated.

For a declared per-element absolute complex error bound epsilon (unity
amplitude units), the maximum Frobenius norm of the 4 x 4 error matrix
is 4 epsilon. If the true S is passive, the observed matrix times any
a has norm at most (1+4 epsilon) norm(a), using the triangle inequality
and the operator norm bounded by the Frobenius norm. Compare exact
squared norms: a strict excess rejects the declared passive model within
the stated error bound. Equality or less only means this particular
witness did not reject. It is not an all-frequency passivity certificate,
a way to correct a measured matrix, or a proof of fixture quality.

The optional `oma.copper_through.passivity_witness(sample, incident,
element_error_ppm)` accepts integer complex incident coefficients and
an explicit error budget in ppm covering all 16 complex entries, including
quantization. It never derives an error allowance from file resolution.
For the invented matrix above, 49999 ppm still contradicts passivity;
at 50000 ppm the conservative bound equals the observed ratio, so this
witness withholds rejection. Use a separate, justified uncertainty at
each frequency, preserve complex measurements, and investigate calibration,
reference impedances or fixture errors rather than declaring passive
hardware has somehow produced gain.

Replay: `pytest -q tests/test_copper_coherent_passivity.py`.
The original signed-through tool is unchanged; no new VNA or PCB data
and no frozen model calibration are implied.
