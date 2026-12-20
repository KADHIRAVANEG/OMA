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
