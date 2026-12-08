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
