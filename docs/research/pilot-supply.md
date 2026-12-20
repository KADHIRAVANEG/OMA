# AC supply comparability in the Gigabit pilot

For the first paired run, use the same metered input path and scope. If the
meter exports them, retain RMS-voltage and voltage-frequency evidence for the
same accepted windows as active power, with model, range/mode, element, epoch,
update IDs, coverage evidence and source transitions. A same-time host poll
can return a stale update or one covering a different aperture. Do not infer
whole-window behavior from a display glance or partial span.

- [ETSI ES 203 136 §6.1](https://www.etsi.org/deliver/etsi_es/203100_203199/203136/01.02.01_60/es_203136v010201p.pdf#page=10)
  gives a lab condition of 230 V ±5% and 50 Hz ±1% for nominal 230 V equipment.
  Those conditions do not establish matching at OMA's effect size.
- [WT310E communications manual](https://cdn.tmi.yokogawa.com/1/6198/files/IMWT310E-17EN.pdf)
  distinguishes voltage, voltage frequency and active power, and discusses
  synchronizing reads to data updates. Verify the actual meter and mode.
- [Cisco's nominal-input switch figures](https://www.cisco.com/c/en/us/products/collateral/switches/catalyst-1200-series-switches/nb-06-cat1200-ser-data-sheet-cte-en.html)
  are not a local slope or an idle subtraction. Do not correct switching
  power supplies by V² or change mains wiring for this check.

## What the optional replay says

Declare the chronological ABBA/BAAB capture roster and the two resolution
thresholds before seeing the outcomes. A is reference and B is candidate.
Use same-plane AC summaries with an identified export and scope covering
exactly the accepted power window. Report means and worst cross-medium
differences of window means separately. The latter can flag two opposite
excursions whose mean cancels. Its lower bound is safe but may be loose when
pairs share observations. These are not waveform or stability tests, not
statistical intervals, and not a substitute for the service and meter gates.
A compatible summary is limited to its declared screen. Equal-leg weights
are not pooled time or useful bits.

A conditional voltage-only calculation is separate from the as-run result.
Under an independently justified common affine response, subtract slope
times B-minus-A voltage from the as-run contrast. The model domain must cover
the actual voltage regime, not just the displayed means. The code checks
those declared means against the domain but cannot establish the regime or
slope from them. Match other relevant conditions; the frequency screen alone
cannot rule out all other effects. Do not fit the slope to these paired legs:
if the voltage step occurs only in B, these observations cannot separate the
two causes. No general correction for nonlinearity or different sensitivities.

```sh
PYTHONPATH=src python -m oma.pilot_supply_io docs/research/pilot-supply-synthetic.json
```

The invented block has zero midpoint shift but a +4 V supply contrast and
+40 mW as-run power contrast. With an invented independent ±20 mW/V response
bound, the voltage-only common-input interval is −40 to +120 mW; no ranking
follows. If an actual difference remains confounded, keep the as-run
configuration-plus-supply observations and rerun under comparable conditions
or withhold the common-condition result. The fixture does not run a meter or
supply, certify the lab, or assert that OMA has seen such a voltage excursion.
