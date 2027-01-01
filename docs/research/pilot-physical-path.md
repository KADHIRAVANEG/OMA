# Match the physical paths before interpreting switch-pair power

Record ordered left/right switches, actual port locations, installed module
tokens, medium assembly, unchanged host access paths, traffic profile and
meter boundary. A shared vendor model label or connected-link indicator
cannot establish that the installed module did not change. Use short bench
aliases bound to the actual hardware record; keep real serials private.

Freeze the ordered two-media roster before capture. Treat native RJ45 versus
an optical SFP as a comparison of configured systems, not as a same-cage
substitution. Even a genuine same-cage comparison changes the installed
interface electronics along with the medium. Neither design isolates the
material alone. Nominal compatibility must be checked against the exact
switch, firmware, module and operating conditions; this program does not
use module names to guess support. [Cisco transceiver guidance](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/Administration-Guide/catalyst-1200-admin-guide/status-and-statistics.html)
is example manufacturer context, not a qualification of OMA's setup.

## Freeze inactive module population

For both copper and fiber arms, record each relevant optical cage as empty
or occupied by the exact module alias, separately from its administrative,
link and traffic states. Freeze one comparison question in advance:

- Already dual-equipped switches: keep module population constant and
  compare active paths under the declared configurations.
- Separately provisioned switches: record the intended population in each
  arm, including its settling conditions. Do not mix either population
  halfway through a counterbalanced block.

[INF-8074i, SFP MSA Table 1 and notes 2 and 8](https://members.snia.org/document/dl/26184#page=22)
separates optical transmitter disable from the transmitter and receiver
supply connections. Link down or laser off cannot establish zero draw for
a seated module, nor prove the switch removed its supply. The
[Catalyst 1200 PHY command reference](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/cli/C1200-cli/phy-diagnostics-commands.html#show-fiber-ports-optical-transceiver)
defines the displayed current as transmitter bias, not total module input
current; multiplying by displayed supply voltage is not module input power.

Invented equal-service example: two-switch copper AC power with empty
cages 8.00 W, copper with inactive optical modules seated 8.20 W, active
fiber 8.10 W. Fiber-minus-copper is +0.10 W for the separately provisioned
question and -0.10 W for the dual-equipped question. These are not hardware
readings; the 0.20 W difference is whole-system state change, not isolated
module draw. Counterbalancing cannot repair a change in the comparison
question. Do not subtract catalog power or assumed idle draw. This scope
record adds no separate bench experiment or hardware compatibility claim.

## Separate module population from forwarding path

For the first isolated two-switch bench, keep only the selected inter-switch
path physically connected for the test VLAN in each arm. A seated unused SFP
may stay in its cage without an attached fiber. Record the unused path state
separately; do not disable loop protection. The
[Cisco Catalyst 1200 spanning-tree guide](https://www.cisco.com/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/Administration-Guide/catalyst-1200-admin-guide/spanning-tree.html#rstp-interface-settings)
distinguishes a port that is blocked from forwarding from one that can forward;
the state can also depend on the VLAN's spanning-tree instance. A carrier
indicator is not evidence of the selected data path.

If the two intended arms each deliver 100,000 exact records per direction
and their invented AC powers are 8.00 W and 8.10 W, the observed +0.10 W can
fit either of these histories:

| Actual inter-switch forwarding path | Same observed service and power | Interpretation |
| --- | --- | --- |
| Copper, then fiber | Both windows fully delivered | Compare configured systems only if the other evidence gates pass |
| Copper in both windows | Both windows fully delivered; unused path state changed | No qualified medium contrast |

These are constructed alternatives, not switch readings or estimated module
draw. If a later experiment deliberately permits parallel paths, bind the
actual forwarding path for the test VLAN through the accepted interval and
corroborate it with [scope-qualified counters](pilot-counter-evidence.md).
Host receipts, whole-port totals and endpoint identity alone cannot identify
the traversed medium. Withhold the ranking if attribution is incomplete
or contradictory. Reuse the existing reconnect and path review; no extra
metered control is implied.

For each accepted half-open power window, supply a time-bound identity record
tied to the declared clock and capture. Only a witnessed continuous interval
can qualify a full window; two matching edge photos or polls are not proof.
A mismatch within the window prevents qualification even if another record
covers the window. Missing or partial matching evidence remains unresolved.
These are identity checks, not replacements for rate, duplex, errors,
clock continuity, loss margin or meter qualification. Do not convert
diagnostic optical power or transceiver fields to total AC watts.

```sh
PYTHONPATH=src python -m oma.pilot_path_io docs/research/pilot-path-synthetic.json
```

The synthetic control keeps the two cage IDs the same yet changes the token
of the right-hand module; the comparator capture is a mismatch. A separate
missing capture is unresolved. No real device, configuration change, support
claim, measurement, or observed substitution is involved.
