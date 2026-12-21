# Verify continuous evidence for pilot energy

Meter readings can be missing inside a correctly aligned traffic window.
[Yokogawa's WTViewerFreePlus documentation](https://tmi.yokogawa.com/solutions/products/power-analyzers/power-measurement-application-software/wtviewerfreeplus-for-wt300-series-included/)
notes that host software may not collect every update when an instrument
updates faster than the host can read. This does not by itself prove gaps in
any file or interruption of an independent internal accumulator.

- For **integrated bins**, record each interval and integrated energy bounds
  with known units and electrical boundary. Point power polls are not bins.
  Do not interpolate gaps, count overlapping intervals twice, or prorate a
  partly overlapping integral. Select complete bins or obtain justified support.
  A gap requires independently defensible nonnegative power bounds for that
  interval; without it, withhold the whole-window energy and ranking.
- For an **internal cumulative counter**, check a continuous, valid meter-owned
  integration epoch, correct channel, matched and fresh endpoints and no reset
  or rollover. Missing host polls between two valid endpoints need not mean
  missing integration. Apply stated instrument accuracy, display rounding and
  edge-alignment separately. At a 0.01 Wh display increment over 600 seconds
  per medium, display rounding alone can shift the paired watts by 0.12 W.
- Apply the [matched service gate](paired-link-measurements.md) independently.
  Coverage is not evidence that delivered bits, errors or link state match.

## Reproduce the interior-gap witness

Run separately for copper and fiber. The argument below is a **fictional**
power envelope used only to test the calculation:

```sh
for medium in copper fiber; do
  PYTHONPATH=src python -m oma.meter_coverage_io \
    "docs/research/fixtures/pilot-meter-${medium}-synthetic.csv" \
    --start-us 0 --end-us 600000000 --gap-power-uw 0 16000000
done
```

Both windows have a two-second interior gap. Filling it with the recorded
average powers, 8.00 W and 7.98 W, creates an apparent 12 J fiber saving.
Widening with the illustrative envelope gives 4784–4816 J and
4772.04–4804.04 J, respectively. They overlap, so equal delivered bits do not
support a ranking. Without the optional cap the CLI reports unknown total
energy. These are synthetic software fixtures, not hardware measurements.

Use the [cumulative display export screen](pilot-meter-display-export.md) to
normalize two independently witnessed counter readings and plan a resolution
budget without treating it as qualified energy.

Even a meter-owned counter needs a separately qualified
[integration provenance record](pilot-meter-integration-provenance.md).
