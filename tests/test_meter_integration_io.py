import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.meter_integration_io import replay


def test_synthetic_replay_never_accepts_duplicate_evidence_keys():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')


def test_pinned_example_distinguishes_continuity_from_unbounded_substitution():
    path = Path("docs/research/fixtures/meter-integration-synthetic.json")
    report = json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "oma.meter_integration_io", str(path)], text=True
        )
    )
    assert report["correction_uj"] == ["-2400000", "2400000"]
    assert report["mean_w"] == ["1999/250", "2001/250"]
    altered = json.loads(path.read_bytes())
    altered["range"]["full_range_record"] = None
    unqualified = replay(json.dumps(altered).encode())
    assert unqualified["mean_w"] is None
    assert unqualified["reasons"] == ["range_record_incomplete_or_unknown"]
