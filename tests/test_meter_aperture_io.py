import json
import subprocess
import sys

import pytest

from oma.meter_aperture_io import replay


def test_replay_does_not_treat_poll_or_update_timestamp_as_aperture():
    row = {"token": "1", "scope": "run", "energy_pj": [0, 10], "power_uw": [0, 20]}
    with pytest.raises(ValueError, match="actual_us"):
        replay({"scope": "run", "accepted_us": [0, 2], "rows": [row], "uncovered_power_uw": None})


def test_cli_rejects_duplicate_fields(tmp_path):
    fixture = tmp_path / "duplicate.json"
    fixture.write_text('{"scope":"a","scope":"b"}', encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "oma.meter_aperture_io", str(fixture)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "duplicate JSON key: scope" in result.stderr
    assert not result.stdout


def test_fixture_shows_apparent_6000_mw_can_straddle_6200_mw():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.meter_aperture_io",
            "docs/research/fixtures/meter-aperture-synthetic.json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["uncovered_us"] == [[1000, 20000], [100000, 101000]]
    assert payload["full_window_pj"] == [480000000000, 680000000000]
    assert payload["full_window_mean_uw"] == [[4800000, 1], [6800000, 1]]
