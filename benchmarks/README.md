# Reproduce benchmarks

From repository root: `oma benchmark scenarios --output results`.
This runs all six YAML scenarios, writes per-scenario strict JSON and aggregate
CSV, distance and BER sensitivity CSV files, a conditional sampled break-even report, and six PNG
figures. Every example input is hypothetical. No benchmark data is measured.
Results are generated locally and ignored by Git; no protected content is uploaded.

Record Python and dependency versions with `pip freeze` alongside externally
shared results. Matplotlib rendering can vary across versions; numerical outputs
are deterministic for identical inputs. Default comparisons retain configured
operating points; the break-even report explicitly normalizes traffic and raw rate.

## Matched full-duplex sensitivity study

Run the separate [matched-link study](../docs/research/matched-link.md) with
`python -m oma.matched_link benchmarks/matched-link-hypothetical.json --output results/matched-link.json`.
This is a reproducible hypothetical stress test, not a calibrated benchmark or a
measured comparison.

### Reproduce from a source distribution

The source distribution bundles the benchmark input and simulator sources. With
Python 3.12 or newer, unpack the locally built or supplied source archive and run
this from the extracted directory:

```sh
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link \
  benchmarks/matched-link-hypothetical.json --output matched-link.json
```

No simulator dependencies are needed for this one module. The wheel contains
the module but not the benchmark input; pair it with the JSON from the same
revision. The full `oma benchmark` CLI still needs the package dependencies.

CI compares the default JSON report byte-for-byte across the repository source,
editable installation, built wheel and extracted source distribution. This
checks numerical and report consistency, not bit-for-bit reproducibility of the
archives or physical validation of the model. Preserve the source revision,
input JSON and report together when sharing an analysis.
