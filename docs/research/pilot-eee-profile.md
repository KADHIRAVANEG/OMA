# Record operational Ethernet power settings before comparing media

The proposed two-switch AC measurement includes switch ports carrying
host-facing traffic as well as the inter-switch link. A configured
Energy Efficient Ethernet (EEE) toggle does not establish that it is
operational on any link. If the operating state differs, a power
difference could belong to the whole implementation rather than the
medium alone.

Freeze a roster of the in-scope links and both endpoints, mapped by role
for each configuration. Record exact hardware, firmware, port ID and
link mode. Use a verified read-only source for each endpoint. The
[Catalyst 1200 `show eee` guide](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/cli/C1200-cli/eee-commands.html#show_eee)
separates administrative and operational status, and illustrates an
enabled configuration without an operational link partner. This is an
example for supported gear, not blanket evidence about an installed
switch or an optical port.

Take snapshots tightly bracketing each accepted energy window using a
declared time basis and predeclared maximum lag. Preserve separately the
raw device outputs, timestamps and the evidence used to exclude changes
of configuration, link resets and renegotiation. An identical pair of
snapshots can miss a mid-window change. Mark the witness unknown if it
cannot be substantiated; the replay trusts a normalized witness flag,
not the command log itself. Record unsupported, unreadable and unknown
separately in the source record; do not turn a missing report into an
operational “off.” Use “not applicable” only with evidence specific to
both endpoints and the actual link mode. It is not interchangeable with
“off.”

| Screen result | Consequence for interpretation |
| --- | --- |
| Same observed operational profile | No EEE mismatch found by this gate; other controls still needed. |
| Operating state differs by role | Treat any otherwise qualified result as a comparison between the complete implementations. |
| Missing evidence, contradictory endpoints or a change | Withhold the profile conclusion; do not infer constant settings. |

The gate does not test actual Low Power Idle entry, refresh or residency,
prove control of other power settings, or estimate watts. Do not subtract
an assumed EEE offset. Even with a matched EEE profile, match delivered
service and meter scope separately. Use the existing
[bench readiness gates](pilot-bench-readiness.md); this check does not
authorize hardware access or changes to network settings.

## Synthetic replay

```sh
python -m oma.pilot_eee_io docs/research/fixtures/pilot-eee-synthetic.json
```

In both invented configurations all ports are administratively on. The
two host-facing link roles agree operationally, but the uplink is on in
one and off in the other. The result is implementation-bundle only; it
does not report a power difference. Removing just one endpoint's final
snapshot instead makes the evidence insufficient.
