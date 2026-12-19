import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.marker_clock_io import replay


def test_replay_refuses_ambiguous_or_live_evidence_labels():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b'{"evidence":"bench","plan":{},"exchanges":[]}')


def test_invented_fixture_replays_bound_and_refuses_a_clock_step():
    path = Path("docs/research/fixtures/marker-clock-synthetic.json")
    report = json.loads(
        subprocess.check_output([sys.executable, "-m", "oma.marker_clock_io", str(path)], text=True)
    )
    assert report["bound"] == {"interval_us": [-8, 3], "reasons": []}
    altered = json.loads(path.read_bytes())
    for row in altered["exchanges"]:
        for k in "abcd":
            row[k]["uncertainty_us"] = 1
    assert replay(json.dumps(altered).encode())["bound"]["interval_us"] == (-10, 5)
    altered["exchanges"][-1]["clock_b"]["epoch"] = "after-large-step"
    assert replay(json.dumps(altered).encode())["bound"]["interval_us"] is None
