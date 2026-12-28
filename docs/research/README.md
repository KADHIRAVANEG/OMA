# Matched copper/optical comparison: run and interpret

Use Python 3.12 or later. From the repository root, replay the
bundled benchmark with no package installation on Linux or macOS:

```sh
PYTHONPATH="$PWD/src" python3 -B -S -P -m oma.matched_link \
  benchmarks/matched-link-hypothetical.json --output results/matched-link.json
```

See [the full method](matched-link.md) for the virtual-environment,
Windows and CSV paths and exact frozen report digests. See also the
[assumptions](assumptions.md), [limitations](limitations.md),
[prior art](prior-art.md) and [measurement evidence](measurement-evidence.md).

The bundled input exercises five lengths and four loads for 20
hypothetical cases at 32 Gb/s raw per direction. At a positive load,
the electrical and optical paths must both qualify across the
declared loss-budget bounds before a strict energy comparison is
eligible. Energy per useful bit uses common modeled delivery, not
receiver measurements.

| Load per direction | Model outcome for jointly eligible 5, 15 and 25 cm |
| --- | --- |
| Idle | No energy-per-bit comparison |
| 10% | Copper lower across the model bounds |
| 50% | No strict ordering |
| 100% | Optics lower across the model bounds |

The 35 cm and 45 cm positive-load comparisons are withheld because
the copper path does not pass across all stated loss-budget bounds.
The approximately 25.96 cm joint guaranteed loss-budget limit is not
an energy crossover distance. Within this input, changing length
changes the loss qualification and propagation delay, not energy
ordering at a fixed load. Actual component measurements could change
the model and its conclusions.

For a future physical comparison, start with the
[bench readiness](pilot-bench-readiness.md) and
[operator card](pilot-operator-run-card.md). Match delivered service,
declare both endpoints' power boundary and synchronize useful-byte
and energy observations. Preserve uncertainty, rejected runs and
reconnect variability. A Gigabit Ethernet pilot studies the method,
not the 32 Gb/s model. The [offline framing controls](link-framing-reference.md)
are a separate experimental protocol preparation track.

The selected [OMA Link P1 profile](oma-link-p1.md) defines an offline finite
record experiment and includes an independently checked implementation.
