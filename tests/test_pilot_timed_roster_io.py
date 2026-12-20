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
