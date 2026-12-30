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

The bundled input and the five source files named in the manifest use explicit
LF checkout attributes ([Git attributes](https://git-scm.com/docs/gitattributes#_eol)).
Without these, a checkout configured for CRLF could reproduce the same numerical
report but produce different input and source hashes. The Windows source-replay
job compares each of those raw checkout files with the corresponding Git blob
before checking the frozen report. This does not normalize the manifest's hash
inputs: locally edited or externally copied files are still hashed exactly as
read. The manifest JSON also records the Python implementation and version, so
it need not be byte-identical between different Python versions.

### Build-backend compatibility

The minimum setuptools requirement is 77.0.1, separately from the
Python runtime requirement. The
[setuptools PEP 639 migration guide](https://setuptools.pypa.io/en/stable/userguide/license_migration.html#requiring-a-compatible-setuptools)
documents support for a string license expression and license-file list
from 77.0.0. Version 77.0.0 was not available from the package index
queried here; the first tested available version is 77.0.1.

A disposable Python 3.12 environment reproduces the old declared floor
75.0.0 failing at license metadata validation before forming an sdist.
With 77.0.1 the sdist and wheel build successfully. The dedicated
minimum-backend CI job selects the exact declared floor rather than
allowing the latest resolver-selected version to mask a lower-bound
incompatibility. It checks unchanged license expression and included
LICENSE/NOTICE bytes, then independently replays the frozen JSON and
CSV from source, wheel installed without dependencies, and extracted
sdist. The separate normal build remains in CI. No license terms or
model bytes are changed by the build requirement correction.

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

## Independent numeric reference check

The replay audit above confirms reproducibility against the same runner.
For the bundled study, an additional test uses a separate corner-enumeration
reference, with exact rational values parsed directly from the declared
decimal input literals and no imported model helpers:

```sh
pytest -q tests/test_matched_link_independent_oracle.py
```

The test invokes the source CLI independently for the original 20-case
grid, the optical idle +0.18 W control, and the copper fixed-loss +3 dB
control. For each of the resulting 60 modeled rows, it enumerates all
128 joint endpoint selections per medium and checks absolute power,
loss margin, loss verdict, aggregate useful ceiling, one-way latency,
energy per useful bit, both strict utilization domains and matched
power difference. The domain reference intersects every strict
inequality between the independent power corners rather than solving
only the model's selected affine bound. Numeric display values use a
small floating comparison tolerance (relative 1e-13, absolute 1e-12);
feasibility, comparison classes, exact domain membership and withheld
metrics use exact decisions. It also rejects deliberately changed
reports with duplex-aggregate rather than per-direction serialization,
a useful ceiling on an uncertain copper link, and a factor of 1,000
error in energy units.

This increases the independently checked coverage of the analytical
results and units. It is verification of the stated equations and
input box, not validation that those hypothetical inputs describe
hardware or that a physical end-to-end measurement has occurred.
