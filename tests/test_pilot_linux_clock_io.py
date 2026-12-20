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
