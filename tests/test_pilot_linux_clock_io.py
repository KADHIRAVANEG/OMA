import pytest

from oma.pilot_linux_clock_io import replay


def test_replay_preserves_an_absent_host_and_rejects_noninteger_allowance() -> None:
    session = {"host": "traffic", "boot": "first", "namespace": "first", "capture": "trial"}
    run = {"allowed_suspend_ns": 10, "expected_sessions": [session], "observations": []}
    assert replay(run) == {
        "kind": "local_suspend_diagnostic_only",
        "status": "unknown",
        "hosts": [{"session": session, "status": "unknown", "in_service_ns": None}],
    }
    with pytest.raises(ValueError, match="integer nanoseconds"):
        replay({**run, "allowed_suspend_ns": False})
    with pytest.raises(ValueError, match="expected fields"):
        replay({**run, "unexpected": 1})


def test_twenty_second_example_needs_an_inner_witness_to_attribute_excess() -> None:
    from pathlib import Path

    from oma.pilot_replay_suite import load_json

    case = load_json(Path("docs/research/pilot-linux-suspend-synthetic.json"))
    assert isinstance(case, dict)
    joined = replay(case)
    assert joined["status"] == "exceeds_allowance"
    assert joined["hosts"][0]["in_service_ns"] == {
        "lower_ns": 19_999_920_000,
        "upper_ns": 20_000_080_000,
    }
    case["observations"][0]["inner"] = None
    outer_only = replay(case)
    assert outer_only["status"] == "unknown"
    assert outer_only["hosts"][0]["in_service_ns"]["lower_ns"] == 0
