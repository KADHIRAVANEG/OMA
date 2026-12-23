# Local acquisition with incremental receipt files

The larger offline audit reads raw rows directly. That does not show that
a collector can write those rows. This local control exercises the
existing receive adapter and raw writer during a finite software run,
rather than accumulating all datagrams in a list and writing them later.

On Linux, choose a fresh output directory:

```sh
export PYTHONPATH=src
scratch=$(mktemp -d)
python -m oma.pilot_local_stream "$scratch/run" --count 8192 --size 1448
```

The existing OMA1 frame and deterministic local payload recipe are unchanged.
Two anonymous connected Unix datagram endpoints queue one message each way
before their corresponding receive calls. Each successful send return is
recorded and each observation is passed to the raw writer immediately.
The control is limited to 16,384 records per direction. It has no scheduled
offered rate, independent hosts, Ethernet port, or external IP destination.
Because offering the next pair depends on finishing both writes, use the
[independent-offer stall control](pilot-independent-offer-schedule.md)
when preparing a rated-load rehearsal.
A socket or write error aborts; a partial directory remains without a
completed-run report. Neither a normal file close nor its report attests
durable storage or capture completeness.

## Inspect and replay the retained files

The completion report includes closed-file sizes and SHA-256, separate
sender and receiver files for each direction, writer counts, and application
read envelopes. Use the original command's planned count and size rather
than inferring them from a receipt. Compare file hashes from the report
against independently reopened files, for example:

```sh
sha256sum "$scratch/run/"{forward,reverse}/{raw-receipts,sender-attempts}.csv
```

The hashes are consistency checks generated after close, not signatures.
For the forward direction, use stream 17 and the preserved diagnostic read
envelope (`START` and `END`, from the forward report's read_envelope_us)
only to reproduce this local control:

```sh
python -m oma.pilot_raw_window "$scratch/run/forward/raw-receipts.csv" \
  --capture local-stream --direction forward --epoch local-monotonic \
  --stream-id 17 --max-rows 8192 --first-seq 0 --end-seq 8192 \
  --useful-octets 1448 --start-us "$START" --end-us "$END" \
  --bitmap-budget-bytes 2048 --local-duplex
python -m oma.sender_offer_io "$scratch/run/forward/sender-attempts.csv" \
  --capture local-stream --direction forward --stream-id 17 \
  --first-seq 0 --end-seq 8192 --useful-octets 1448
```

Repeat with reverse, stream 18 and its separate envelope. The envelopes
span the observed application read calls; they are not predeclared meter
windows, packet arrival latency, or evidence that the recorder could
observe unretained traffic.

## Observed local software run

Executed on Linux on 23 December 2026, 8192 planned 1448-octet payloads
per direction. Independently reopened both raw files and both sender
ledgers; the file sizes and SHA-256 values matched the report, and the
separate command-line receiver and sender replays produced:

| Direction | Raw CSV bytes | Sender CSV bytes | Retained rows | Accepted sends | Exact useful bit bounds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forward | 24,592,449 | 392,184 | 8192 | 8192 | 94,896,128–94,896,128 |
| Reverse | 24,592,449 | 392,184 | 8192 | 8192 | 94,896,128–94,896,128 |

CSV size varies with timestamp text length in subsequent executions.
Here each raw file exceeds the small-bundle 16 MiB cap. The separate
single-pass reader therefore handled it without changing that cap.
The reports explicitly withhold capture completeness and service
qualification. The equal bit bounds only reflect all planned unique
payloads verified in those retained local files.

At the illustrative 800 Mb/s useful, 30 s and 1448-octet profile,
2,071,824 whole messages per direction would require at least 6,099,449,856
raw hex bytes per direction, before timestamps, labels and further
artifacts. This is a calculated lower bound (not measured throughput or
disk demand after compression). At 100 Mb/s that term is 762,431,232 bytes.
Do not use this short local acquisition to qualify either traffic profile.
The next actual bench step still requires a selected acquisition method,
scope, suitable storage and independently established full-window coverage.
