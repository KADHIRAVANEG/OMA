# A zero on retry cannot recover a cleared event

The [Yokogawa WT310E-series communications manual, §§6.14 and 7.4](https://cdn.tmi.yokogawa.com/1/6198/files/IMWT310E-17EN.pdf)
separates the current condition from the read-to-clear extended event
register. On supported instrument configurations, zero-based bit 8 is
the element 1 current peak-over event. The data-ready example also
reads the extended event register. A logger that keeps only the ready bit
can therefore consume a peak event without retaining it.

For an approved exact-model shakedown, verify the element, active-event
transition filter, initial inactive condition and ownership of every
read/clear operation during the measurement epoch. Preserve each issued
read's identity, owner, issue time, reply or known missing reply, and
close time on the accepted time base. Keep every bit of a successful
reply. Do not add an issued request for a canceled poll that never
reached the instrument. If a request may have executed and a reply
is lost or truncated, an empty retry does not restore that evidence.
Unexpected reset, filter change, reader, partial ledger or unverified
initial condition cannot support a clean result.

The opening clear must complete before the accepted window starts, or
at its start. The final read must be issued at or after the window ends.
For a positive flag to be attributed definitely inside the half-open
window, the previous acknowledged clear's **issue** must be at or after
the window start and the positive response must arrive strictly before
the window end. This bounds the unknown instrument execution times
conservatively. If the positive bracket crosses an edge, preserve the
flag without claiming it occurred inside. An observed positive is not a
count, excursion magnitude or duration. A complete negative history
excludes only the declared target flag, not all clipping conditions.

```sh
python -m oma.meter_latched_status_io docs/research/fixtures/meter-latched-status-synthetic.json
```

The synthetic middle reply 257 contains both data-ready and current-peak
bits. The final reply is zero. If the middle reply is lost, the
accepted-window result is unknown. The code sends no commands and no
instrument was tested. Use other evidence for current floor, voltage
and other channels, and [internal integration substitutions](pilot-meter-integration-provenance.md).
