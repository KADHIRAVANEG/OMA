# Receiver power does not qualify the optical channel

The [two-sided receiver screen](optical-receiver-window.md) answers whether
the declared optical input lies between sensitivity and overload limits.
A channel insertion-loss requirement is a separate gate. For the same
route loss interval, subtract maximum and minimum loss from the applicable
cap to bound spare channel margin. Zero lowest margin passes that inequality
with no spare budget. A margin straddling zero is unresolved. Do not look
up cap values by port speed alone: use the matching optic/service, fiber,
operating profile, reference planes and sourced distance scope. Check each
direction separately.

[Cisco's Gigabit SFP data sheet, Tables 2–4](https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/gigabit-ethernet-gbic-sfp-modules/datasheet-c78-366584.html)
requires the receiver and insertion-loss criteria together. For its
1000BASE-SX OM3 maximum guaranteed reach example, the channel cap is 5 dB.
An invented 6 dB route gives −15.5 to −9 dBm with the stated launch limits.
That is inside −17 to 0 dBm, yet one decibel over the channel cap at the
specified maximum distance. At a shorter distance the table footnote
allows that more loss may be permitted; without an applicable cap the
shorter example is unresolved, not failed on the maximum-distance row.
None of these are measured OMA routes or evidence of 32 Gb/s compatibility.

Reproduce all three checks from the repository root:

```sh
PYTHONPATH=src python -m oma.optical_channel_io \
  docs/research/fixtures/optical-channel-illustration.json
```

If a compatible Catalyst 1200 and documented optics are borrowed,
the [read-only optical diagnostic](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/cli/C1200-cli.pdf#page=681)
can help catch unexpected imbalance before and after a reconnect. Record
the installed module and port identities, firmware, timestamps, loss of
signal and raw TX/RX milliwatts. Match A TX to B RX and B TX to A RX.
Nonpositive, unavailable or unsupported readings are not quantitative.
This diagnostic is not calibrated channel loss, an error-rate test, or
AC energy evidence, and it must not populate the channel loss field by
default. Neither scalar gate proves link service or compliance.

When selecting an embedded route, use the separate
[joint loss and dynamic response worksheet](optical-dynamic-route-evidence.md);
its synthetic control demonstrates that identical scalar losses can hide
different sampled separations.

The illustration uses one explicit scope for all rows. Its replay refuses
unexpected fields, repeated JSON keys and duplicate route IDs. Previously,
adding a route-specific `scope` with a different fiber silently retained the
global OM3 cap and returned a passing result. Separate differently configured
routes into separate scoped fixtures; do not override the shared configuration
inside a row. The unchanged illustration digest identifies the input bytes,
not independently verified provenance or a physical qualification.
