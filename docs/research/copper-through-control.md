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
