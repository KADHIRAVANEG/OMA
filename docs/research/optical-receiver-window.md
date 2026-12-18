# Two-sided optical receiver window

The matched-link benchmark checks an available loss allowance; it does not
model overload. This separate scalar sensitivity check asks whether a passive
optical path is **both** strong enough at the weak corner and weak enough at
the bright corner. It does not amend the original 20-case results or qualify
the OMA hardware. A receiver with a maximum permitted input can make a short
route infeasible. A [Cisco Gigabit SFP data sheet](https://www.cisco.com/c/en_in/products/collateral/interfaces-modules/gigabit-ethernet-gbic-sfp-modules/product_data_sheet0900aecd8033f885.pdf#page=2)
provides a product-specific example; no parameters from that module are used
in the synthetic case, and its guidance does not transfer to this design.

## Freeze the reference boundaries

For the launch, passive path, and receiver limits, give a common power metric,
wavelength band, service profile, environment range, and launch/receive
reference planes. Point your source labels at the actual evidence. Do not
equate average optical power and optical modulation amplitude merely because
both are in dBm. The profile should identify lane rate, waveform and error
criterion. Include temperature and other relevant operating conditions.
Matching labels attest a consistent declaration, not the truth of its source.

Use passive insertion loss in dB and launch/receive bounds in dBm at those
planes. For minimum received power, subtract the highest loss from the weakest
launch; for the maximum, subtract the lowest loss from the brightest launch.
The worst weak margin is weakest receive minus highest sensitivity threshold
minus weak reserve. The worst bright margin is the lowest permitted bright
limit minus highest receive minus bright reserve. Both nonnegative is within
the declared bounds; equality leaves zero spare margin. A failed side is
distinct from an unresolved side. If even the optimistic receiver window
is empty after reserves, it cannot pass. Evaluating independent corners does
not give the probability of an unfavorable combination.

## Separate length, padding and service

A positive slope can produce a minimum length under overload and a maximum
length under sensitivity. If the bounds cross there is no guaranteed length.
A zero slope may leave a mathematical upper endpoint unbounded; that is not
a physical transmission claim. At fixed distance extra loss can improve the
bright side while spending weak-side margin. A nominal added loss with
symmetric tolerance must satisfy the weak and bright limits at opposite
tolerance edges. This models a scalar pad only, not dispersion, reflections,
receiver eye closure, FEC, protocol compliance, or safety qualification.

```sh
PYTHONPATH=src python -m oma.optical_window_io \
  docs/research/fixtures/optical-window-synthetic.json
```

The invented unpadded range is **0.15–0.25 m inclusive**. At 0.025 m it is
too bright across the stated bounds, and at 0.40 m too weak. A synthetic
3 dB option with ±0.25 dB error clears both corners at the shorter point;
the 8 dB candidate makes it too weak. None of these values specify real
hardware. The tool withholds numeric results on scope mismatches and does
not compare energy. See the separate [matched-link study](matched-link.md)
and its service assumptions before interpreting any power ranking.
