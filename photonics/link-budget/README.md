# Reference optical operating-window budget

Run `python -m oma.engineering hardware/prototype/design.json --output
photonics/link-budget/prototype-budget.json`. The report is analytical, not measured.

Source: Broadcom AV02-1501EN (2023-05-31), pp.7,9–12. At its specified 60-mA drive
and temperature conditions TX power spans −16.5…−7.6 dBm and the illuminated RX
window is −21.6…−9.5 dBm. A short link can exceed the upper limit. Manufacturer
reference figures already account for specified coupling/connector interfaces;
do not double count them. The configured extra 0.5-dB loss and 1-dB reserves are
explicit exploration assumptions for the 1-m bench setup, not cable measurements.

P_rx = P_tx − additional loss. Sensitivity margin = weakest P_rx − sensitivity;
overload margin = maximum allowed P_rx − strongest P_rx. Both must exceed reserve.
The current candidate has 4.6-dB sensitivity margin and **−1.4-dB overload margin**,
so its reference operating window is not closed. Additional attenuation may solve
one side while worsening the other; it must be measured and matched to actual
current/power, not inferred from fiber length alone.

51 ohms ±5% and datasheet forward-voltage screening give about 41.6–78.4 mA with
an assumed saturation-voltage range. Those voltage limits are specified at a
reference current, so this is not a guaranteed nonlinear current bound. Nominal
60.4 mA does not guarantee the 60-mA optical extrema across corners. Required next
work: measure drive current, optical output and received power; select a current
or characterized attenuator giving adequate margins; rerun all circuit checks.
No optical operation or semiconductor safety certification is claimed by this budget.
