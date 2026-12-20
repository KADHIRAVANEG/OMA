import pytest

from oma.pilot_timed_roster_io import replay


def absent():
    return {
        "scope": "lab",
        "clock_epoch": "capture-clock",
        "planned": [
            {
                "id": "p",
                "block_us": [0, 100],
                "reference_us": [5, 40],
                "candidate_us": [50, 95],
                "min_gap_us": 10,
            }
        ],
        "outcomes": [],
        "witnesses": [],
        "envelopes": [],
    }


def test_replay_preserves_absent_block_and_rejects_schema_drift() -> None:
    data = absent()
    assert replay(data)["blocks"] == [
        {"id": "p", "captures": None, "service": None, "timing": None, "eligible": False}
    ]
    assert replay(data)["roster_order"] == "unavailable"
    with pytest.raises(ValueError, match="expected fields"):
        replay({**data, "untrusted_classification": "qualified"})


def test_exact_lineage_bound_is_conditional_and_keeps_both_operands() -> None:
    data = absent()
    data["outcomes"] = [
        {"id": "p", "scope": "lab", "service": "met", "captures": ["a", "b"], "delta_uw": None}
    ]
    data["witnesses"] = [
        {"capture": "a", "epoch": "capture-clock", "start_us": [10, 11], "end_us": [20, 21]},
        {"capture": "b", "epoch": "capture-clock", "start_us": [60, 61], "end_us": [70, 71]},
    ]
    boundary = {"plane": "both-switches", "duration_us": 10}
    data["lineage"] = [
        {
            "id": "p",
            "scope": "lab",
            "retained": {
                "arm": "reference",
                "capture": "a",
                "boundary": boundary,
                "record": "meter-a",
                "power_uw": [800, 820],
            },
            "missing": {
                "arm": "candidate",
                "capture": "b",
                "boundary": boundary,
                "source": "limit-not-meter",
                "rationale": "synthetic",
                "power_uw": [950, 1020],
            },
        }
    ]
    result = replay(data)
    assert result["conditional_mean_uw"] == (130, 220)
    assert result["roster_mean_uw"] is None
    assert result["lineage"][0]["retained_meter"]["record"] == "meter-a"
    assert result["lineage"][0]["conditional_bound"]["source"] == "limit-not-meter"
    data["witnesses"].pop()
    with pytest.raises(ValueError, match="timing-qualified"):
        replay(data)


@pytest.mark.parametrize(
    ("case", "timing", "mean", "order"),
    [
        ("qualified", "qualified", (30000, 85000), "reference_lower"),
        ("rejected", "rejected", None, "unavailable"),
    ],
)
def test_only_clock_evidence_changes_the_full_roster_result(case, timing, mean, order) -> None:
    from pathlib import Path

    from oma.pilot_replay_suite import load_json

    path = Path(f"docs/research/pilot-timed-roster-{case}-synthetic.json")
    result = replay(load_json(path))
    assert result["blocks"][1]["timing"]["overall"] == timing
    assert result["blocks"][1]["service"] == "met"
    assert result["roster_mean_uw"] == mean
    assert result["roster_order"] == order
    if case == "rejected":
        assert result["observed_mean_uw"] == (-70000, -50000)
