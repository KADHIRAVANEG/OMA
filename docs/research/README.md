# Copper–optical comparison: run and interpret

Use Python 3.12 or later. From the repository root:

```sh
python -m pip install -e .
python -m oma.matched_link benchmarks/matched-link-hypothetical.json --output results/matched-link.json
```

The bundled input tests five lengths and four loads, for **20 hypothetical cases** at 32 Gb/s raw per direction. At nonzero load both loss budgets must pass across their bounds before the energy comparison is eligible. Energy per useful bit uses a common modeled payload rate, not receiver measurements.

| Load per direction | Result on the jointly eligible 5, 15 and 25 cm routes |
| --- | --- |
| Idle | No energy-per-bit comparison |
| 10% | Copper lower across the model bounds |
| 50% | No strict ordering |
| 100% | Optics lower across the model bounds |

At positive load, the 35 cm and 45 cm cases are withheld because the copper channel does not pass across all bounds. The roughly **25.96 cm joint loss-budget limit is not a distance–energy crossover**: in the worked case, distance changes link qualification and propagation delay, not power or ideal goodput at a given load.

[Matched-link method](matched-link.md) · [Assumptions](assumptions.md) · [Limitations](limitations.md) · [Measurement evidence](measurement-evidence.md)

For a physical comparison, first qualify a named copper path and optical path at equivalent delivered service and a stated error criterion. Log useful bytes and energy over the same windows, count both endpoints inside one declared boundary, and characterize instrument uncertainty and reconnect variability. A Gigabit Ethernet pilot would test that method, not validate the 32 Gb/s model.
