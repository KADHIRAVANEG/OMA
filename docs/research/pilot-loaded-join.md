# Check one loaded Gigabit comparison from receiver to meter

This optional analyst-side check is a single-pair shakedown, not a
complete experiment or a validation of the 32 Gb/s model. Qualify the
installed paths, sender sequence coverage, link/settling state, clock
mapping, packet integrity, and instrument settings independently first.
A matching profile ID references verified traffic settings (size,
direction, offered rate and pacing); it does not verify them by itself.

| Freeze before capture | Attach after capture |
| --- | --- |
| One accepted half-open window per medium and their common clock epoch | Separate receiver evidence for A→B and B→A mapped to those exact windows |
| Profile and per-direction minimum rate, matching tolerance and allowed packet loss/gap | Complete receiver export for each direction; preserve the export and its filtering rule |
| Same two-switch AC boundary on both configurations | Actual integrated-energy bins in microjoules, mapped to the same window; point watts are not integrated bins |

The offline `oma.pilot_loaded.evaluate` joins only those accepted
windows. Keep energy unavailable for a missing receiver, stale timestamp,
incomplete export, wrong boundary or unbounded meter gap. Do not copy a
close-by row or subtract a linked-idle result. Reject overlapping bins
and bins crossing the selected edges rather than prorating them.
The check assumes valid common-clock mapping and does not cover uncertain
endpoints: resolve or bound those upstream before using this exact-window
example. Reuse a profile only when its underlying settings actually match.

## Reproduce and interpret the invented controls

```sh
PYTHONPATH=src pytest -q tests/test_pilot_loaded.py
```

A short software-only positive control delivers 100 distinct 1000-byte
payloads per direction over 2 ms; one repeated receipt does not increase
the denominator. The total is 1.6 million useful bits per medium, or
400 Mb/s in each direction. Invented exact-window copper and fiber energy
bounds of 16.000–16.100 and 15.600–15.700 mJ give 10,000–10,062.5 and
9,750–9,812.5 pJ per useful bit. The control intentionally uses a short
window for offline replay, not a recommended meter integration length.
A stale receiver record and a one-microsecond gap both withhold the
ranking. Equal total useful bits with opposite directional mismatches
also withhold it.

A qualified strict ordering is not yet a practical saving: the fixture
resolves an absolute 100 pJ/bit floor, but not a relative 3% floor.
Increasing the fiber upper bound to 16.000 mJ makes the energy intervals
touch, withholding even a strict ordering. Apply the
[predeclared practical threshold](pilot-practical-savings.md) and repeat
independently in the [fixed roster](pilot-block-roster.md) before making
a comparative claim. Retain raw sources, exact commands, analysis version,
and every rejection. No instrument resolution, Gigabit hardware result,
bit-error rate or high-rate motherboard claim follows from the fixture.
