# Auditing a matched-link benchmark report

The [matched-link study](matched-link.md) compares **hypothetical** assumptions.
A successful audit checks that the program replays the report from the supplied
input; it is not an independent validation of the model or evidence of measured
performance.

## Reproduce and check the report

Run from the repository root with Python 3.12 or newer:

```sh
export PYTHONPATH="$PWD/src"
config=benchmarks/matched-link-hypothetical.json
report=results/matched-link.json
python -B -S -P -m oma.matched_link "$config" --output "$report"
python -B -S -P -m oma.matched_link_audit "$config" "$report"
```

The bundled scenario should report 20 verified cases. The audit uses the
original input supplied separately, not the assumptions claimed by the report.
If it encounters a mismatch, it exits with status 2 and prints the first
differing JSON location, such as `$["cases"][0]["comparison"]`. JSON indentation
and object key order are immaterial. Case order and numeric value types must
match after parsing; alternative spellings of the same parsed number are not
a byte-level distinction here.

## Record exact bytes used

```sh
python -B -S -P -m oma.matched_link_manifest "$config" "$report" \
  > results/matched-link-manifest.json
```

Keep the manifest with the original input and report. It records SHA-256 hashes
of the two exact files and relevant package sources, with the Python runtime
version. Compare hashes when exchanging those files with a reviewer: even a
whitespace-only rewrite changes the report digest. A matching manifest is
neither a signature nor proof of authorship, when the run occurred, or the
underlying assumptions' physical validity.

### Distinct modeled coordinates

The deterministic distance and utilization axes must each contain distinct
coordinates at the model's numeric precision. Repeating an input coordinate
does not add a different sensitivity case or an independent observation.
For example, an invented grid with distances [0.05, 0.05] m and utilizations
[0.2, 0.2] previously replayed and reported four rows, but only one distinct
coordinate pair. The runner and independent auditor now reject repeated
normalized axis values (including numeric aliases such as 0 and 0.0)
before producing or verifying a report. The input order of valid distinct
coordinates is preserved, and the original 20-case grid is unchanged.
