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

## Optional follow-up: distinguish a medium comparison from a policy comparison

Run this only after the same-medium copper shakedown has established repeatable
service and energy windows. A copper-fiber comparison can reverse sign solely
because the copper baseline uses a different EEE policy. Sivaraman et al.,
[Computer Communications 50 (2014), 110-118](https://doi.org/10.1016/j.comcom.2014.02.019),
measured EEE power dependence on packet load, size and burst behavior on three
particular switches. Their measured values are not corrections for OMA.

Prespecify three arms within a block:

| Arm | Inter-switch connection | Required policy witness |
| --- | --- | --- |
| A | Fixed copper cable and ports | EEE deliberately disabled and observed non-operational at both ends |
| B | Exact same copper hardware and ports | EEE observed operational at both ends |
| C | Fixed chosen optical implementation | Record actual state at both ends or documented not applicable |

A and B must differ only in the isolated inter-switch EEE policy; keep the
host-facing links and all other settings fixed. The optical arm need not
have a controllable EEE setting. Do not infer that C is off. The Catalyst
1200 guide cited above includes examples of remote capability, operational
status and resolved timers; these are not measurements of idle residency.
Verify speed and duplex after renegotiation. No global setting changes or
changes to shared networks are part of this design.

Hold the offered packet sizes, release schedule, bursts and directional phase
fixed. Match both directions of unique delivered useful service as well as
duration and joint AC measurement boundary; apply the normal settling,
transition-history and uncertainty checks. Retain all three qualified windows
together, including any failed block rather than selecting the favorable arm.
Six possible orders ABC, ACB, BAC, BCA, CAB, CBA balance each arm in each
position twice and each directed adjacent pair twice within blocks. This is
an optional order roster, not evidence that carryover cancels or a prescribed
18-run startup requirement. Control block boundaries and prior state separately.

The following **invented exact values** illustrate the reporting rule,
not measured switch performance. Each window lasts 600 s and delivers
240,000,000,000 useful bits in each direction.

| Arm | Joint energy (J) | Energy (pJ/useful bit) |
| --- | ---: | ---: |
| A | 4800 | 10000 |
| B | 4620 | 9625 |
| C | 4700 | 58750/6 |

The optical implementation uses 100 J less than A but 80 J more than B;
B uses 180 J less than A. The two optical contrasts answer different
implementation questions. Within one matched block,
(C - B) - (C - A) = A - B in joules; the identity in pJ/useful bit holds when
each contrast uses the correct normalized arm values. It is not a transferable
EEE adjustment. With uncertain bounds, preserve the shared C observation
rather than treating the two differences as independent or subtracting an
assumed power offset. A three-arm design without a controlled optical on/off
pair cannot identify a medium-by-EEE interaction or an intrinsic medium
effect. Report every qualified contrast with its arm identities and bounds.

The executable synthetic test in `tests/test_pilot_eee.py` uses the existing
service, energy and operational-profile gates to reproduce the two opposite
rankings. A missing optical policy witness withholds the profile conclusion
even though the energy arithmetic alone is unchanged. No hardware has been
configured or measured.
