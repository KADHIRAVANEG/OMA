"""Reproduce offline planning verdicts without sending network traffic."""

import json
from pathlib import Path

import pytest

from oma.ethernet_service_io import analyze, main


def test_plan_cli_preserves_asymmetric_directions(tmp_path, capsys):
    plan = {"schema": 1, "link_bps": 1000000000}
    for name, rate in (("forward", 500000000), ("reverse", 400000000)):
        plan[name] = {
            "reserved_bps": 0,
            "streams": [{"frame": {"udp_payload_octets": 64}, "target_useful_bps": rate}],
        }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan))
    assert main([str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["forward"]["status"] == "exceeds_declared_budget"
    assert report["reverse"]["status"] == "within_ideal_budget"
    with pytest.raises(ValueError, match="duplicate JSON"):
        analyze(b'{"link_bps":1,"link_bps":2}')


def test_documented_fixture_preserves_independent_reserve_and_required_wire_rate():
    root = Path(__file__).resolve().parents[1]
    path = root / "docs/research/fixtures/pilot-ethernet-directional-synthetic.json"
    report = analyze(path.read_bytes())
    assert report["forward"]["offered_wire_bps"] == "1015625000"
    assert report["reverse"]["slack_bps"] == "167500000"
