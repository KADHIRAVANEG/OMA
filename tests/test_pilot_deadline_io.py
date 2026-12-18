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


def test_archived_fixture_retains_all_receipts_but_withholds_deadline_pass(capsys):
    import hashlib
    from pathlib import Path

    from oma.pilot_deadline_io import main

    directory = Path(__file__).resolve().parents[1] / "docs" / "research" / "fixtures"
    plan = directory / "pilot-deadline-plan-synthetic.json"
    data = directory / "pilot-deadline-observations-synthetic.json"
    assert main([str(plan), str(data)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["plan_sha256"] == hashlib.sha256(plan.read_bytes()).hexdigest()
    assert report["observations_sha256"] == hashlib.sha256(data.read_bytes()).hexdigest()
    result = report["deadline_service"]
    assert result["verdict"] == "unresolved"
    assert (result["intended_packets"], result["definite_misses"], result["possible_misses"]) == (
        4,
        0,
        2,
    )
    assert [r["state"] for r in result["packets"]] == [
        "timely",
        "timely",
        "deadline_uncertain",
        "deadline_uncertain",
    ]
