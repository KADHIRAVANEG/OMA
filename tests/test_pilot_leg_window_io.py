import pytest

from oma.pilot_leg_window_io import replay


def test_bounds_replay_refuses_unbracketed_point_metadata():
    payload = {
        "scope": "bench",
        "epoch": "one",
        "block": "a",
        "block_us": [0, 22],
        "reference_us": [0, 10],
        "candidate_us": [12, 22],
        "gap_us": 2,
        "captures": ["ref", "cand"],
        "witnesses": [{"capture": "cand", "epoch": "one", "received_at_us": 12}],
    }
    with pytest.raises(ValueError, match="start_us end_us"):
        replay(payload)
