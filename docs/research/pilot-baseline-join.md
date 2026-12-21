# Join linked-idle evidence to the actual power capture

A physical-path verdict, an idle label and a meter result can each be correct
and still describe different captures. This optional analyst-side replay joins
one copper and one fiber baseline. It does not redefine the first loaded-rate
comparison, drive hardware, or pool idle energy with useful payload.

1. Freeze the two physical paths and chronological power windows
   using the [physical path audit](pilot-physical-path.md).
   The endpoint join uses ordered length-prefixed switch/port IDs. It derives
   the idle profile token from the installed path ID, so matching port IDs
   cannot silently substitute another cable assembly or a stale time window.
2. Run the [linked-idle gate](pilot-linked-idle.md) on that exact interval,
   capture and clock epoch. It checks coverage at each endpoint separately
   from zero offered and delivered workload. An internally consistent idle
   file with shifted timestamps cannot qualify the meter's window.
3. Attach the upstream-qualified mean power interval for that exact capture
   and accepted meter boundary. Freeze raw evidence and provide distinct
   qualified identities or independently attributed view IDs; different
   aliases alone cannot prove independence or instrument calibration.
   Carry the physical, idle and power join statuses independently so that
   missing/failed evidence does not consume a value from a neighboring leg.
4. Only when both legs qualify, show the signed fiber-minus-copper interval
   over the supplied rectangular power bounds. This describes paired
   linked-idle configurations at the declared AC boundary, not passive
   material attribution, causality, a loaded ranking, or an estimate
   of pJ per useful bit. Supply conditions and drift remain separate.

```sh
PYTHONPATH=src python -m oma.pilot_baseline_io docs/research/pilot-baseline-synthetic.json
```

The invented positive control reports −100 to −50 mW. Moving the entire
fiber idle record to another window without changing the meter input
removes the contrast. This is a software qualification example only,
not a measurement, test results for a real switch, or a new mandatory
requirement on diagnostic hardware.
