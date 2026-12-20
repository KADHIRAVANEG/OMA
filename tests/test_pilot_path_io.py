import json
import subprocess
import sys

import pytest

from oma.pilot_path_io import replay


@pytest.mark.parametrize(
    "version,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_replay_only_accepts_declared_synthetic_schema(version: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="synthetic schema"):
        replay(dict(schema=version, evidence=evidence, design=None, slots=[], witnesses=[]))


def test_same_cage_with_substituted_module_is_not_compatible() -> None:
    run = subprocess.run(
        [sys.executable, "-m", "oma.pilot_path_io", "docs/research/pilot-path-synthetic.json"],
        check=True,
        text=True,
        capture_output=True,
    )
    out = json.loads(run.stdout)
    assert out["pairing"] == "same_cages"
    results = out["captures"]
    assert [x["state"] for x in results] == ["compatible", "mismatch", "unresolved"]
    assert results[1]["issues"] == ["b_module_changed"]
