import json
import subprocess
import sys
from fractions import Fraction

import pytest

from oma.pilot_load_io import replay


@pytest.mark.parametrize(
    "version, evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_strict_replay_header(version: object, evidence: str) -> None:
    value = dict(
        version=version, evidence=evidence, low=None, high=None, planned=[], observed=[], limit_uw=0
    )
    with pytest.raises(ValueError, match="version 1 synthetic"):
        replay(value)


def test_fixture_cli_keeps_a_contradiction_and_an_absence() -> None:
    path = "docs/research/pilot-load-line-synthetic.json"
    run = subprocess.run(
        [sys.executable, "-m", "oma.pilot_load_io", path],
        check=True,
        capture_output=True,
        text=True,
    )
    outcome = json.loads(run.stdout)
    assert outcome["evidence"] == "synthetic"
    a, b, c = outcome["holdouts"]
    assert [a["classification"], b["classification"], c["classification"]] == [
        "inconsistent",
        "within_tolerance",
        "not_qualified",
    ]
    assert Fraction(*a["residual_uw"][0]) > 25_000
    assert c["residual_uw"] is None
