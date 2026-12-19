# Continuous meter integration can still contain a replacement interval

A host poll gap and an internal substitution are different. Meter-owned Wh
can span the first, but may already include inserted data for the second.
The [Yokogawa WT310E family manual, §5.4](https://cdn.tmi.yokogawa.com/1/6196/files/IMWT310E-01EN.pdf#page=82)
describes an auto-range transition during which measurement pauses and
post-change data are used in integration. A communication range marker
flags a change; by itself it supplies neither the affected duration nor
the substituted energy. This example is model-specific; verify actual
hardware, firmware, channel, integration mode and log behavior first.

Retain range and status evidence across the same accepted window and
integration epoch as the endpoints, on the intended meter boundary. End
status alone does not establish the whole history. A suitable lab-validated
fixed range avoids the described auto-range mechanism, but peak clipping
and the minimum-current threshold may still distort the integral. Unless
those risks are excluded within the stated record and uncertainty model,
withhold this estimate. A normalized witness requires external evidence:
this replay does not read vendor logs, prove a calibration, or recover
missing records.

For a fully timed substitution the correction to the reported import
energy equals actual segment energy minus the segment energy already
inserted. Take opposite corners of those two bounds. Use nonoverlapping
segments with unique identities and support for every replacement; for
partial or unbounded intervals, repeat or withhold. Ordinary counter
uncertainty must already be included in the input bounds; do not apply
this correction twice or also add a host-gap estimate to integrated Wh.
This adjudicator assumes nonnegative imported energy, not signed net
metering or energy returns.

Individual watt rows are another measurement channel: normal-mode
measurement apertures may be shorter than the data-update interval
([manual §2.8](https://cdn.tmi.yokogawa.com/1/6196/files/IMWT310E-01EN.pdf#page=45)).
Neither a regular row count nor a clean integral proves that multiplying
each instantaneous or shorter-aperture value by the poll interval is a
valid full-bin average. Use the separate
[meter coverage method](pilot-meter-coverage.md) only with valid bin semantics.

## Synthetic example

```sh
python -m oma.meter_integration_io docs/research/fixtures/meter-integration-synthetic.json
```

An invented 600 s window reports 4,800 J. Over one independently timed
0.6 s segment, the invented inserted power is 8 W and actual power is
bounded from 4 to 12 W. The correction is −2.4 to +2.4 J, giving
7.996–8.004 W for the whole-window mean. A nominal 3 mW difference
against another result can then straddle zero. These are not manufacturer
specifications, accepted test results or an accuracy budget. Real
comparisons still require matching delivered service, a common metered
scope, and independent timing evidence.

For meters that clear event flags on read, also retain a
[full issued-read ledger](pilot-meter-latched-status.md).
