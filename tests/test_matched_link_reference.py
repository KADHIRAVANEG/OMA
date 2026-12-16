"""Reference expectations for the bundled hypothetical matched-link grid."""

import json
from pathlib import Path

import pytest

from oma.matched_link import run

NOT_COMPARABLE = "not_comparable"
COPPER_LOWER = "copper_lower_throughout_bounds"
UNRESOLVED = "no_strict_advantage_throughout_bounds"
OPTICAL_LOWER = "optical_lower_throughout_bounds"

# Loads 0, 0.1, 0.5 and 1. Worst-case copper loss is 3.5 + 52*d against
# 17 dB allowed; best case is 2.5 + 43*d against 19 dB. Worst-case optical
# loss is 5 + 1.5*d against 9 dB allowed and closes at all five distances.
QUALIFIED = (NOT_COMPARABLE, COPPER_LOWER, UNRESOLVED, OPTICAL_LOWER)
WITHHELD = (NOT_COMPARABLE,) * 4
REFERENCE = (
    (0.05, "within_budget", QUALIFIED),
    (0.15, "within_budget", QUALIFIED),
    (0.25, "within_budget", QUALIFIED),
    (0.35, "uncertain", WITHHELD),
    (0.45, "over_budget", WITHHELD),
)
LOADS = (0, 0.1, 0.5, 1)

# Optical minus copper endpoint power is bounded by
# [0.13 - 0.65*u, 0.22 - 0.40*u] in watts when both media qualify.
DELTAS = (None, (0.065, 0.18), (-0.195, 0.02), (-0.52, -0.18))


def test_bundled_hypothetical_grid_matches_reference():
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    report = run(json.loads(path.read_text(encoding="utf-8")))
    rows = report["cases"]
    expected = [(d, load) for d, _, _ in REFERENCE for load in LOADS]
    assert [(r["distance_m"], r["utilization_per_direction"]) for r in rows] == expected
    for position, (row, (d, load)) in enumerate(zip(rows, expected, strict=True)):
        distance_index, i = divmod(position, len(LOADS))
        _, cu_status, comparisons = REFERENCE[distance_index]
        label = f"{d} m, utilization {load}"
        assert row["comparison"] == comparisons[i], label
        assert row["copper"]["budget_status"] == cu_status, label
        assert row["optical"]["budget_status"] == "within_budget", label
        delta = row["optical_minus_copper_power_w"]
        if comparisons[i] == NOT_COMPARABLE:
            assert delta is None, label
        else:
            assert (delta["lo"], delta["hi"]) == pytest.approx(DELTAS[i]), label
        for medium in ("copper", "optical"):
            qualified = medium == "optical" or cu_status == "within_budget"
            stats = row[medium]
            if qualified:
                assert stats["useful_ceiling_aggregate_bps"] == pytest.approx(
                    57_600_000_000 * load
                ), label
            else:
                assert stats["useful_ceiling_aggregate_bps"] is None, label
            assert (stats["energy_per_useful_bit_pj"] is not None) == (qualified and load > 0), (
                label
            )
