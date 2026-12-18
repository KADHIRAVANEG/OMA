import hashlib
import json

import pytest

from oma.pilot_counter_io import main, replay


def _request():
    identity = {
        "run_id": "synthetic",
        "host_id": "rx",
        "scope": "interface",
        "scope_id": "port",
        "source": "fixture",
        "counter": "drops",
    }

    def sample(value, time):
        return {
            "value": value,
            "identity": identity,
            "epoch": "fixture-epoch",
            "clock": {"id": "fixture-clock", "earliest_us": time, "latest_us": time},
        }

    return {
        "schema": 1,
        "trial": {"run_id": "synthetic", "clock_id": "fixture-clock", "start_us": 0, "end_us": 100},
        "representation": {
            "width_bits": 8,
            "basis": "fixture register",
            "max_events": 9,
            "max_events_basis": "fixture limit",
        },
        "before": sample(250, 0),
        "after": sample(3, 100),
    }


def test_replay_verifies_numeric_result_and_hashes_source_bytes():
    raw = json.dumps(_request()).encode()
    result = replay(raw)
    assert result["input_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["scoped_evidence"] == {
        "status": "scoped_events_observed",
        "reason": "unique_modular_difference",
        "placement": "equal",
        "sample_events": 9,
        "trial_events": {"lo": 9, "hi": 9},
    }
    assert "not_flow_attribution" in result["inference"]


def test_replay_rejects_duplicate_fields_and_boolean_counts():
    raw = json.dumps(_request()).replace('"value": 250', '"value": 4, "value": 250')
    with pytest.raises(ValueError, match="duplicate field"):
        replay(raw.encode())
    raw = json.dumps(_request()).replace('"value": 250', '"value": true')
    with pytest.raises(ValueError, match="expected an integer"):
        replay(raw.encode())


def test_raw_parser_cli_keeps_missing_value_and_source_digest(tmp_path, capsys):
    sample = tmp_path / "snapshot.txt"
    sample.write_text("Udp: InErrors\nUdp: 2\n", encoding="utf-8")
    assert main(["extract-snmp", str(sample)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["value"] is None
    assert result["input_sha256"] == hashlib.sha256(sample.read_bytes()).hexdigest()
