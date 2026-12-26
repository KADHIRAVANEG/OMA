# Matched copper–optical link study

**Status: reproducible sensitivity method, no measured or calibrated result.**

Question: for a short processor-to-accelerator transport, when would an optical
implementation have lower energy per delivered payload bit than a copper
implementation at the same workload, while each meets its own loss budget?

## Run

Use Python 3.12 or newer. From the repository root, run just the matched-link
benchmark without installing dependencies:

```sh
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link \
  benchmarks/matched-link-hypothetical.json --output results/matched-link.json
```

For the full OMA package, use a project virtual environment instead of
installing into system Python. On Linux or macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m oma.matched_link benchmarks/matched-link-hypothetical.json \
  --output results/matched-link.json
```

CI compares the two reports byte for byte. The bundled input yields **20
hypothetical cases**: 3 copper-lower, 3 optical-lower, 3 without a strict
advantage, and 11 not comparable. The last group includes five idle cases
and six positive-load cases where copper does not pass the worst-case loss gate.

The CLI writes a complete temporary report in the destination directory before
replacing the requested file. It refuses an output symlink; pass the intended
file path directly. On POSIX the replacement is a new, owner-only file, so it
does not retain an old report's permissions or update its hardlink aliases.
This prevents partial reports on ordinary write failures, not data loss on
power failure.

The JSON records all inputs and all distance/load cases. It does not modify the
previous six scenarios or their schemas. Array bounds are `[low, high]` and are
treated as independent, closed intervals: not confidence levels, device
tolerances, or probability distributions. The included numerical ranges exercise
the method. None was fitted to data from any actual copper or optical part.

## Tabular results

Use the optional CSV view for plotting or filtering cases:

```sh
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link \
  benchmarks/matched-link-hypothetical.json --format csv --output results/matched-link.csv
```

Rows retain the JSON case order, label every case hypothetical, and include
measurement units in column names. An empty cell means the metric is undefined
or withheld; it is not zero. In particular, a qualified idle case has zero
useful throughput and no energy-per-useful-bit value. A case with an uncertain
budget can still include a provisioned-power range without a valid comparison.
Keep the JSON with the CSV to preserve the input assumptions, latency ranges,
and utilization domains. The default output is still JSON.

## Measurement boundary and equations

- Match the board route length, two active directions, **32 Gb/s raw in each
  direction**, frame size, payload fraction and offered utilization. This is not
  a protocol-compliant or measured 64 Gb/s implementation.
- Per-medium loss margin is allowed loss minus fixed loss minus distance times
  loss per metre. A lower margin of zero or greater is **within budget for all
  stated inputs**; an upper margin below zero is **over budget for all stated
  inputs**; otherwise it is **uncertain**. Classification uses exact rational
  arithmetic on the decimal spellings of the inputs. Historical floating-point
  display approximations are retained except where rounding changes the sign
  of an endpoint; exact zero is not treated as a negative margin. A displayed
  value may round to zero, so the classification is authoritative. This is a
  scalar loss check, not a prediction of bit errors or receiver overload. Future data need a documented
  reference plane, electrical loss at a stated frequency and equalization,
  and optical wavelength, coupling, receiver sensitivity and overload bounds.
- For each implementation, enter the **total** idle watts plus the incremental
  watts from idle to full symmetric traffic, across both endpoints, both
  directions and any shared resources, counted once. Include the relevant
  laser/tuning, modulation, detection, SerDes, equalization, and retiming where
  applicable. Include electrical escape or conversion in both power and timing
  as applicable; document what is out of scope. This model does not derive power
  from loss or map utilization to device power states.
- At utilization *u*, ideal aggregate useful throughput is two times the raw
  per-direction rate times *u* times the common payload fraction. Compare
  energy only when both loss budgets close across the bounds and there is
  positive payload traffic. This ceiling assumes no errors, stalls, or replay;
  matching a target error rate would require calibrated data and a new model
  gate. A single direction would have half the aggregate throughput, **not**
  necessarily half the power.
- One-way frame latency adds serialization at the per-direction rate, path
  propagation from the effective index, and the two endpoint delays in that
  direction. It excludes queues, credits, clock recovery variability, and
  application or protocol round trips. No usable latency or energy is printed
  for uncertain or over-budget cases, or at zero traffic.
- At a positive matched useful rate, compare watts directly: optical minus
  copper is the idle-power difference plus *u* times the full-load-increment
  difference. If its entire interval is below zero, optics is strictly lower;
  if the entire interval is above zero, copper is strictly lower. If the
  interval touches zero, or includes both signs, do not report a strict winner.
  The point and open/closed domain decisions use exact rational operations on
  the shortest round-trippable decimal spelling of each input number. Domain
  endpoints are rounded for JSON output, and ties are excluded. In the example
  at 15 cm, neither 20% nor 55% utilization has a strict winner. Separately,
  the conservative joint reach is about 25.9615 cm; at 26.0 cm the copper
  budget is uncertain, not guaranteed. Neither result is a hardware measurement.

## Provenance

- [Intel's Hot Chips 2024 OCI presentation](https://hc2024.hotchips.org/assets/program/conference/day2/62_HC2024.Intel.Fathololoumi.Final.pdf)
  reports a 32 Gb/s per-wavelength implementation. It motivates the selected
  comparison rate only. Do not reuse that platform's energy number as a
  board-scale end-to-end power or latency bound.
- [IBM's board-level polymer-waveguide demonstration](https://research.ibm.com/publications/160-gbs-bidirectional-polymer-waveguide-board-level-optical-interconnects-using-cmos-cased-transceivers)
  is implementation prior art, not a matched baseline.
- [PCI-SIG Optical Aware Retimer ECN](https://pcisig.com/PCIExpress/ECN/Base/OpticalAwareRetimer)
  is protocol context, not OMA compliance or validated optical integration.

The next evidence gate is to identify one accessible copper channel and one
optical implementation, establish equivalent measurement boundaries, and
document comparable power states, goodput, error criteria, length, and
uncertainty. If data do not support a boundary or a comparison, report that
gap instead of assigning unqualified hardware numbers.

The optional [two-sided receiver-window study](optical-receiver-window.md)
explores both sensitivity and overload without changing this benchmark.
