# Audit receiver records at the edges of a power window

This offline check covers one ordered traffic direction, one capture, and the
timestamp of delivery at the declared application boundary. It does not send
traffic, interpret NIC timestamps, establish clock synchronization, measure
one-way delay or qualify service by itself.

1. Freeze the accepted half-open meter window `[start_us, end_us)` and its
   epoch. Retain the raw receiver records across both edges. Convert each
   delivery timestamp into a **closed** lower/upper interval in that same
   timebase, using independently justified mapping uncertainty. A matching
   epoch label is a join check, not evidence that clocks agree.
2. Export the fields in the [example CSV](fixtures/pilot-receiver-window-synthetic.csv)
   for one capture and direction only. Bring the expected sender sequence
   range from the separate [sender export](pilot-receiver-evidence.md);
   receiver sequence numbers cannot prove what was offered. Verify useful
   payload size and integrity under the frozen test profile. Preserve duplicate
   and rejected rows. The bounded export is meant for an audit or small
   shakedown, not unbounded ingestion of a line-rate trace.
3. A receipt at the exact start belongs to this window; one exactly at the
   end does not. Bounds straddling either edge contribute at most to the
   upper count. Deduplicate by sequence after checking size and integrity
   before counting useful bits. Do not add the same payload twice when one
   copy is confirmed and another straddles an edge.
4. Set `--complete-capture` only with positive evidence that the export
   contains every relevant delivery that could have landed inside, including
   both uncertain edges. Otherwise the upper bound falls back to the full
   frozen sequence range. Keep the exact energy interval and independent
   service qualification separate; the CLI always returns
   `service_qualified: false` and is not a go/no-go verdict.

```sh
PYTHONPATH=src python -m oma.receiver_window_io \
  docs/research/fixtures/pilot-receiver-window-synthetic.csv \
  --capture synthetic-a --direction forward --epoch synthetic-common \
  --start-us 1000 --end-us 2000 --first-seq 100 --end-seq 106 \
  --useful-octets 40 --complete-capture
```

With the invented complete export, sequences 100 and 102 contribute
640 confirmed bits and sequence 101 can raise the upper bound to 960. The
second copy of 102 adds nothing, 103 is at the excluded end, 104 fails
integrity and 105 is absent. Removing the completeness witness widens the
upper bound to 1920 bits. The intervals are conservative deterministic
bounds, not confidence intervals, loss attribution, or bench evidence.

In the separate 1 ms service regression, assigning all 960 bits to the
window appears to meet an invented 800 kb/s directional floor. The full
timestamp interval allows only 640 confirmed bits, or 640 kb/s, so a
matched-service comparison is withheld. No nominal timestamp at the edge
can decide the result by itself.

For the optional OMA1 workload, the [raw receipt normalizer](pilot-raw-receipts.md)
can create this schema from complete application datagram bytes and independently
bounded timestamps. It does not provide a capture or prove completeness.

## Read a larger normalized export without retaining all its rows

For one independently scoped, normalized CSV, supply `--bitmap-budget-bytes`
to stream it through two sequence-indexed bitmaps. Repeated records do not
grow the bitmaps, and a sequence first seen at an uncertain edge may later
count as definite exactly once. The command still rejects a malformed or
wrong-scope row anywhere in the input rather than outputting a partial
result. With the example command above, adding
`--bitmap-budget-bytes 2` yields the same JSON.

The allocated byte arrays total `2 × ceil(frozen sequence count / 8)`.
For an illustrative roster of 2,071,824 sequences, that is 517,956 bytes
per direction, not total program memory and not a raw file-size estimate.
The bound is set by the frozen roster, not by the number of received
rows or duplicates. A smaller supplied budget is refused before records
are read. An incomplete capture still uses the full frozen roster for
the upper delivery bound.

This streams only already normalized bytes from disk. It does not remove the
[small raw bundle limit](pilot-operator-run-card.md#optional-exercise-the-file-path-before-connecting-hardware),
implement a live recorder, establish audit throughput, prove time alignment,
or make any coverage assertion. Use an independently verified acquisition and
normalization path for the full meter window, or withhold the comparison.
