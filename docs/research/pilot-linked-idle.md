# Qualify a linked-idle power window

Do not substitute unplugged power or a gap in packet receipts for a linked-idle
baseline. A useful idle interval keeps the declared connection up at both
measured path endpoints and has no offered or delivered test-application bytes
in either direction. It can still contain Ethernet control or background
traffic. This check does not prove physical silence, verify EEE low-power
residence, or interpret any switch savings counter as AC power.

1. Freeze the capture ID, same link profile, endpoint identities, clock epoch,
   and accepted half-open power window. If the first instrument can only report
   snapshots, preserve them but do not expand them into uninterrupted states
   without a separately witnessed continuity trace.
2. Use co-timed state intervals from each endpoint, with bounded edge times.
   Use only the guaranteed inner span for positive coverage. An observed
   no-link span with positive overlap fails; a merely possible no-link span
   blocks qualification. Definite incompatible assertions at a single endpoint
   remain contradictory. Adjoining half-open windows do not overlap and shared
   covered spans are counted once. Keep missing evidence unresolved.
3. Keep workload offered and delivered byte counts separately for both
   directions and the same accepted window. Missing counts are unknown;
   dropped traffic does not turn a loaded observation into idle. Supply
   provenance stays upstream; matching IDs do not certify that the logs are
   complete. The replay never changes a meter reading or substitutes a baseline.

[Cisco's Catalyst 1200 guide](https://www.cisco.com/c/en/us/td/docs/switches/campus-lan-switches-access/Catalyst-1200-and-1300-Switches/cli/C1200-cli/green-ethernet-commands.html)
describes optional Energy Detect and Short Reach reports separately from EEE.
Verify support on the actual model/port; not every cage or connector qualifies.
These statuses may contextualize an observed state but are not continuity.
[Microchip KSZ9131RNX §6.4](https://ww1.microchip.com/downloads/en/DeviceDoc/00002841C.pdf#page=123)
illustrates why state labels matter: its vendor typical 3.3 V interface case
has a 28.8 mW increment over linked idle and 447.9 mW over normal no-link. This
example is component-level, not the switch's AC input or OMA calibration.

```sh
PYTHONPATH=src python -m oma.pilot_idle_io docs/research/pilot-idle-synthetic.json
```

The invented control qualifies; shortening one guaranteed endpoint span by
one tick leaves the result unresolved, and a nonzero offered count rejects
idle even with zero delivered bytes. Optional analyst-side check only; it
does not drive or configure a device and does not establish hardware results.
