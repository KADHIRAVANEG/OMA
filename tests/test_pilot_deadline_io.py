import json

import pytest

from oma.pilot_deadline_io import replay

STREAM = {"run_id": "r", "stream_id": "s", "direction": "a_to_b"}
RAW_PLAN = json.dumps(
    {
        "schema": 1,
        "stream": STREAM,
        "expected": [0, 1],
        "reference_id": "ref",
        "plane": "host",
        "deadline_us": 1000,
        "guard_us": 0,
        "max_misses": 0,
    }
).encode()
STAMP = {"time_us": [4, 4], "reference_id": "ref", "plane": "host", "calibration_id": "a"}
RAW_OBS = json.dumps(
    {
        "schema": 1,
        "stream": STREAM,
        "sender": [{"sequence": 0, "stamp": STAMP}],
        "receiver": [],
        "complete_receiver_span": None,
    }
).encode()


def test_strict_input_keeps_missing_horizon_unknown_and_rejects_malformed_counts():
    report = replay(RAW_PLAN, RAW_OBS)
    assert report["scope"] == "declared_direction_only_no_throughput_energy_or_phy_validation"
    assert report["deadline_service"]["verdict"] == "unresolved"
    with pytest.raises(ValueError, match="duplicate field"):
        replay(RAW_PLAN.replace(b'"guard_us": 0', b'"guard_us": 0, "guard_us": 1'), RAW_OBS)
    with pytest.raises(ValueError, match="expected an integer"):
        replay(RAW_PLAN.replace(b'"max_misses": 0', b'"max_misses": false'), RAW_OBS)
