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
