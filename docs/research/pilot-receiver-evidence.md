# Count verified useful delivery before comparing link energy

Checks here apply to a single fixed-payload direction and the accepted
window. They do not run traffic, estimate whether the PHY flipped bits, or
measure one-way deadline service. [RFC 4737](https://www.rfc-editor.org/rfc/rfc4737.html)
provides background on packet reordering; the diagnostic here counts first
valid observations below the highest sequence already seen. It is not a
claim of RFC metric compliance or necessarily wire-level reordering.

1. Record the experiment's sender sequence interval independently of the
   receiver, including evidence for the first and last offered packets. The
   CLI's sender CSV contains declared `start_sequence,end_sequence_exclusive`
   ranges for the accepted stream. It checks exact coverage and rejects
   overlapping, gapped or incomplete sender reports. Sender software
   records do not prove serialization on the wire.
2. Normalize receiver observations in arrival order, within the correct
   session, stream, direction and aligned window. Write
   `seq,useful_octets,integrity` where integrity is `pass` or `fail`.
   Use already unwrapped, non-reused sequence numbers; verify integrity by a
   documented method and exclude test metadata from useful byte counts. The
   tool does not unwrap sequence spaces, resolve capture mixups or infer
   integrity from a counter. If window membership is uncertain, first use the
   [timestamped receipt audit](pilot-receiver-window.md), not a guessed filter.
3. Count each once if verified. Keep out-of-range, invalid, wrong-length,
   duplicate and reordered records distinct. Use
   `--complete-receiver-capture` only with independent evidence that all
   qualifying deliveries in this accepted window would have been recorded.
   Otherwise, unobserved sequences may be capture gaps or actual missing
   deliveries; the report keeps bounds and does not claim a cause.
4. Predeclare limits for total missing packets and the longest adjacent
   missing sequence run. The latter counts packet IDs, not elapsed time.
   For the [capture join](pilot-capture-binding.md), save normalized JSON
   separately with `--receiver-summary`; retain this full diagnostic and
   the input digests too. Use `--external-service-verified` only when
   all other required checks have passed independently.

## Replay the synthetic equal-delivery control

```sh
for pattern in scattered clustered; do
  PYTHONPATH=src python -m oma.receiver_evidence_io \
    docs/research/fixtures/pilot-receiver-sender-synthetic.csv \
    "docs/research/fixtures/pilot-receiver-${pattern}-synthetic.csv" \
    --start-sequence 100 --end-sequence 106 --useful-octets 56 \
    --max-missing 2 --max-missing-run 1 --complete-receiver-capture
done
```

Both fixtures deliver four unique packets, or 1792 useful bits. The
scattered fixture has a maximum gap of one and passes the declared
continuity check. The clustered fixture has a gap of two and fails.
Without evidence of complete reception capture, the clustered result is
unresolved instead. These are software controls, not hardware data, a
prediction of network loss, or a requirement for the first throughput run.

If a workload explicitly requires timely delivery, apply the separate
[one-way deadline screen](pilot-deadline-service.md). A throughput-only
run does not acquire a deadline by using this receiver accounting.

For a small OMA1 shakedown, the optional [application offer audit](pilot-sender-offer.md)
can build the sender ranges from independently scoped attempt results. It
withholds them rather than silently changing the frozen roster when offers fail.
