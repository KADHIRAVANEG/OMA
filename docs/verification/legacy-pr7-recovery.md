# Recover old simulation fixes without reverting newer research

On 26 December 2026, the historical draft [PR #7](https://github.com/KADHIRAVANEG/OMA/pull/7)
was compared against main at commit
`6903cabfec3cae69e2ab4735f5bcb3d7960bab9e`. It has conflicts in the
firmware implementation, firmware tests, evidence manifest, firmware README
and matched-link tests. Merging that stale branch directly would risk undoing
the intervening Target A fixes and source-boundary work.

Three independent defects were reproduced on current main before selectively
recovering their fixes:

| Control | Before correction | Required result |
| --- | --- | --- |
| Exact declared loss margin: 0.3 dB allowed, 0.1 dB fixed, 1 dB/m at 0.2 m | Computed -5.55e-17 dB and incorrectly classified over budget | Exact zero and within declared budget; no real margin claim |
| Failed template link in a two-endpoint scenario | Logical path retained, delivered rate 0, false latency 0 s | Logical path retained, delivered rate 0, latency unavailable (JSON null) |
| Valid scenario named break-even with both electrical and optical configurations | Benchmark exits successfully but summary replaces the scenario JSON | Both scenario reports and a separate summary retained |

The loss decision uses the exact rationals from the input's decimal spelling,
not a tolerance that could admit a genuinely negative margin. Historical
numeric display approximations are preserved when their signs agree, preserving
the frozen worked example. Case-insensitive duplicate scenario names are also
rejected before writing. No firmware source, tracked hardware evidence or
historical simulated case inputs are changed by this recovery. The frozen
20-case benchmark remains a hypothetical study; restoring the guards does
not establish a measured link.

Replay the recovered controls:

```sh
pytest -q tests/test_benchmark_exports.py tests/test_topology_latency.py tests/test_matched_link.py
```

The current firmware already preserves the forward sequence high-water mark,
excludes clean duplicate/late frames from accepted goodput and tests wrap and
half-range ambiguity. A later correction also excludes damaged candidates from
sequence evidence, while retaining their raw mismatch and CRC counters. The
old draft would instead classify a damaged late candidate as reordered. The
newer firmware implementation and tests must be retained, not reverted.
The current branch does not close or merge the old PR.
