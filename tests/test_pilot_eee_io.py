import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_eee_io import replay


def test_replay_does_not_allow_conflicting_evidence_labels():
    with pytest.raises(ValueError, match="duplicate field"):
        replay(b'{"evidence":"bench","evidence":"synthetic"}')
    with pytest.raises(ValueError, match="synthetic"):
        replay(b'{"evidence":"bench","left":{},"right":{},"max_bracket_us":2}')


def test_pinned_two_switch_fixture_and_missing_edge():
    path = Path("docs/research/fixtures/pilot-eee-synthetic.json")
    result = json.loads(
        subprocess.check_output([sys.executable, "-m", "oma.pilot_eee_io", str(path)], text=True)
    )
    assert result["screen"]["status"] == "implementation_bundle_only"
    assert result["screen"]["mismatched_roles"] == ["uplink"]
    data = json.loads(path.read_bytes())
    data["right"]["after"].pop()
    missing = replay(json.dumps(data).encode())
    assert missing["screen"]["status"] == "insufficient_evidence"
    assert missing["screen"]["right"]["reasons"] == ("after:port_roster_mismatch",)
