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
