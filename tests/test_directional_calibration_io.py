import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from oma.directional_calibration_io import replay


def test_replay_rejects_duplicate_fields_even_when_top_level_is_missing_fields():
    with pytest.raises(ValueError, match="duplicate field: evidence"):
        replay(b'{"evidence":"hardware","evidence":"synthetic"}')


def test_replay_rejects_a_measured_evidence_label():
    raw = b'{"evidence":"measured","plan":{},"samples":[],"holdout":{}}'
    with pytest.raises(ValueError, match="only synthetic"):
        replay(raw)


FIXTURE = Path("docs/research/fixtures/directional-calibration-synthetic.json")


def test_pinned_fixture_matches_expected_cli_report():
    result = json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "oma.directional_calibration_io", str(FIXTURE)], text=True
        )
    )
    assert result["input_sha256"] == sha256(FIXTURE.read_bytes()).hexdigest()
    assert result["interaction"] == {
        "status": "within_margin",
        "reasons": [],
        "residual_w": ["-1/25", "1/25"],
    }
    assert result["holdout"] == {
        "status": "outside_margin",
        "reasons": [],
        "residual_w": ["9/50", "11/50"],
    }


def test_replay_never_rounds_float_power_to_fit():
    data = json.loads(FIXTURE.read_bytes())
    data["samples"][0]["power_w"][0] = 3.99
    with pytest.raises(ValueError, match="decimal or rational strings"):
        replay(json.dumps(data).encode())
