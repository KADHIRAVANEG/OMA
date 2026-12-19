import subprocess
import sys

from oma.pilot_block_roster_io import replay


def test_empty_outcomes_leave_the_planned_block_explicit():
    result = replay(
        {
            "scope": "lab",
            "planned": [{"id": "slot", "span_us": [0, 100]}],
            "outcomes": [],
            "envelopes": [],
        }
    )
    assert result["absent_blocks"] == ("slot",)
    assert result["roster_order"] == "unavailable"


def test_duplicate_fields_fail_without_output(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"scope":"x","scope":"y"}', encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "oma.pilot_block_roster_io", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "duplicate field: scope" in result.stderr
    assert not result.stdout
