import hashlib
import json

import pytest

from oma.pilot_reconnect_io import main, replay

PLAN = b"""{
 "schema":1,
 "strata":[{"medium":"copper","profile":"linked-idle"},{"medium":"copper","profile":"load"}],
 "minimum_per_stratum":2,
 "settle_us":0,
 "budget":{"minimum_effect_mw":100,"acceptable_reconnect_mw":40},
 "setup_id":"setup","boundary_id":"both-ac","clock_id":"clock"
}"""


def test_empty_observations_report_incomplete_and_keep_exact_source_digests(tmp_path, capsys):
    a = tmp_path / "plan.json"
    b = tmp_path / "observations.json"
    a.write_bytes(PLAN)
    b.write_bytes(b'{"schema": 1, "attempts": []}')
    assert main([str(a), str(b)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["plan_sha256"] == hashlib.sha256(a.read_bytes()).hexdigest()
    assert report["observations_sha256"] == hashlib.sha256(b.read_bytes()).hexdigest()
    assert report["result"]["status"] == "insufficient_evidence"
    assert len(report["result"]["strata"]) == 2


def test_parse_rejects_duplicate_keys_and_boolean_thresholds():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(PLAN, b'{"schema":1,"attempts": [], "attempts": []}')
    with pytest.raises(ValueError, match="expected integer"):
        replay(PLAN.replace(b"40", b"true"), b'{"schema": 1, "attempts": []}')


def test_replay_archived_control_can_abstain_fail_and_pass(tmp_path, capsys):
    from pathlib import Path

    fixtures = Path(__file__).resolve().parents[1] / "docs" / "research" / "fixtures"
    plan = fixtures / "pilot-reconnect-plan-synthetic.json"
    observations = fixtures / "pilot-reconnect-observations-synthetic.json"
    assert main([str(plan), str(observations)]) == 0
    report = json.loads(capsys.readouterr().out)["result"]
    assert report["status"] == "insufficient_evidence"
    last = report["attempts"][-1]
    assert last["status"] == "unresolved"
    assert last["change"]["absolute_lo_mw"] == "20"
    assert last["change"]["absolute_hi_mw"] == "50"

    data = json.loads(observations.read_text())
    adjusted = tmp_path / "adjusted.json"
    for energy, expected in (
        ([806_000_000, 807_000_000], "rework_bench"),
        ([802_000_000, 804_000_000], "screen_pass"),
    ):
        data["attempts"][-1]["after"]["energy_bounds_uj"] = energy
        adjusted.write_text(json.dumps(data))
        assert main([str(plan), str(adjusted)]) == 0
        assert json.loads(capsys.readouterr().out)["result"]["status"] == expected


def test_cli_refuses_overlapping_shared_reconnect_fixture(capsys):
    from pathlib import Path

    fixtures = Path(__file__).resolve().parents[1] / "docs" / "research" / "fixtures"
    with pytest.raises(SystemExit) as err:
        main(
            [
                str(fixtures / "pilot-reconnect-plan-synthetic.json"),
                str(fixtures / "pilot-reconnect-overlapping-witness-synthetic.json"),
            ]
        )
    assert err.value.code == 2
    out = capsys.readouterr()
    assert out.out == ""
    assert "distinct physical transition witnesses overlap" in out.err
