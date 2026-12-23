# Single-pass raw receipt replay

The small raw-bundle path must retain its 16 MiB and 100,000-row bounds.
For a larger immutable raw export, an offline analysis can instead parse
one raw row at a time and feed its timestamped receipt directly to the
existing two-bit-per-planned-sequence bitmap auditor. It need not construct a
second normalized CSV or load every receipt into memory. The CLI requires
the independent scope, stream, roster, time interval, row limit and bitmap
budget. It emits one final summary only after consuming the entire input;
an invalid final row or exhausted row limit rejects the entire report.

No writer, network or instrument is opened. This path is deliberately
**unbound**: there is no writer report, digest attestation or coverage
witness. Even when every sequence has a valid receipt, the report says
capture completeness and service qualification are false. Preserve the
untouched input and external custody, clock, drop, boundary and sender
evidence separately. Do not use this path to bypass a rejected small bundle.
The bitmap budget is not a bound on total memory, parsing time or storage.

## Reproducible large-file control

Generate a synthetic file in a fresh directory; timestamps are invented.
The sequence roster is 0 through 119,999. Deliberately omit seq 2, duplicate
seq 0 and modify one byte of seq 119,999 before recomputing its CRC.

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
python - "$scratch/raw.csv" <<'PY'
import csv, sys
from oma.pilot_frame import PilotFrame, local_duplex_payload
from oma.pilot_frame_io import RAW_COLUMNS
with open(sys.argv[1], "x", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(RAW_COLUMNS)
    for seq in range(120000):
        if seq == 2:
            continue
        payload = local_duplex_payload(18, seq, 64)
        if seq == 119999:
            payload = bytes([payload[0] ^ 1]) + payload[1:]
        row = ["synthetic-large", "reverse", "sim", 10, 10,
               PilotFrame(18, seq, payload).encode().hex()]
        w.writerow(row)
        if seq == 0:
            w.writerow(row)
PY
python -m oma.pilot_raw_window "$scratch/raw.csv" \
  --capture synthetic-large --direction reverse --epoch sim \
  --stream-id 18 --max-rows 120000 --first-seq 0 --end-seq 120000 \
  --useful-octets 64 --start-us 0 --end-us 20 \
  --bitmap-budget-bytes 30000 --local-duplex
```

In a Linux software execution on 23 December 2026, the generated file had
120,000 records plus header, 25,320,065 bytes, SHA-256
`b4f3c005ee61225d4ee22c82165f537a1c26498f38e2153dc5664b019dbc949f`.
Both prior small-output limits would exclude it. The bitmap allocation is
2 × ceil(120000/8) = 30,000 bytes; this is not a process-memory measurement.
With the same scope, interval and roster, the outputs were:

| Mode | Verified unique records | Useful bit bounds |
| --- | ---: | ---: |
| CRC-only (omit the local-duplex option) | 119,999 | 61,439,488–61,440,000 |
| Exact planned payload | 119,998 | 61,438,976–61,440,000 |

The duplicate adds no bits. A comparison using exact payloads rejects the
CRC-consistent substitute, and the unbound missing receipt cannot lower the
upper bound. With max-rows reduced to 119,999, the same full file ended with
exit 2 and no JSON result. These are offline synthetic data controls, not
observations of packet loss or Ethernet performance. The remaining practical
gap is a full-window acquisition method that can retain defensible
independent scope, timing and coverage evidence at the selected bench rate.
