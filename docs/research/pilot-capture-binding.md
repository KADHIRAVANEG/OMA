# Bind captures to the planned trial before comparing them

Matching durations and valid file hashes do not identify which switch run
produced a file. Two independent meter exports can each start at zero and
cover 600 seconds. With equal traffic, giving the copper file to fiber and
the fiber file to copper can reverse a well-separated result.

Before collecting, assign the session, run IDs, medium, role and measurement
boundary in an independent trial record. While acquiring, record the clock and
epoch and bind each file to its acquisition record. Role identifies the meter
or the receiving side of each direction; boundary identifies the physical
power feeds or the application payload counting boundary for that role.
An independently justified exact origin offset can translate local
timestamps into the accepted trial timebase. A shared clock label does not
establish phase, rate or drift; use the separate
[measurement checks](paired-link-measurements.md) and withhold this replay
if the mapping is not established. Do not use this command to calibrate clocks.

## Offline replay format

- Plan: JSON object with integer `schema: 1`, `copper` and `optical` trial
  objects. A trial has `common` (integer `start_us` and `end_us`) and three
  `captures`. Each capture has `identity`, matching local `local` times and
  signed integer `offset_to_trial_us`. Identity keys are `session`, `run`,
  `medium` (copper or fiber), `role` (meter, forward_receiver or
  reverse_receiver), `boundary`, `clock` and `epoch`.
- Sidecar per raw capture: JSON object with integer `schema: 1`, a `window`
  in the same capture shape and the lowercase raw-file `sha256_hex`. Bind
  the digest when acquiring or normalizing data, not after assigning folders
  based on which values look plausible. Preserve any source acquisition log
  when normalizing. Identical bytes can legitimately appear in two roles.
- Meter raw file: [integrated energy-bin CSV](pilot-meter-coverage.md) in
  that capture's local time. Receiver raw file: normalized JSON containing
  integer `unique_payload_bits_lo` and `unique_payload_bits_hi`, and boolean
  `service_qualified`. The last field must result from an independent
  directional service/error test. This replay does not count packets or
  establish that the operator's labels are correct.

Run `python -m oma.capture_replay_io PLAN` with three
`--copper SIDECAR RAW` and three `--optical SIDECAR RAW` arguments plus
`--minimum-bps` and `--tolerance-ppm`. The tool reads only supplied paths.
Missing roles, duplicate roles, changed bytes, conflicting metadata, or
unsupported schema produce an error instead of a joined energy ranking.
A verified join can still be inconclusive under the normal coverage and
directional service gates. Standalone tools remain unchanged.

The synthetic fixtures in `tests/test_capture_replay.py` use 600-second runs
with exact delivered-bit counts, 4799–4801 J for copper and 4739–4741 J for
fiber. Test with `pytest -q tests/test_capture_identity.py tests/test_capture_replay.py`.
The correct join ranks fiber lower; swapping raw files or moving the
file and sidecar together is rejected. These are test inputs, not hardware
measurements or evidence of a fiber advantage.
