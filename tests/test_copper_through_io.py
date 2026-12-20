import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.copper_through_io import replay


@pytest.mark.parametrize(
    "schema,kind",
    [
        (True, "synthetic_equal_ref_single_ended"),
        (2, "synthetic_equal_ref_single_ended"),
        (1, "measured"),
        (1, "mixed_mode"),
    ],
)
def test_replay_rejects_other_encodings(schema: object, kind: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(
            dict(
                schema=schema,
                kind=kind,
                evidence=None,
                expectation=None,
                map=None,
                samples=[],
                expected=[],
            )
        )


def test_fixture_and_wrong_maps_keep_complex_phase(tmp_path: Path) -> None:
    path = Path("docs/research/copper-through-synthetic.json")

    def run(p: Path) -> list[dict[str, object]]:
        raw = subprocess.run(
            [sys.executable, "-m", "oma.copper_through_io", str(p)],
            check=True,
            capture_output=True,
            text=True,
        )
        frequencies: list[dict[str, object]] = json.loads(raw.stdout)["frequencies"]
        return frequencies

    assert [row["state"] for row in run(path)] == ["compatible", "compatible", "missing"]
    x = json.loads(path.read_text())
    scratch = tmp_path / "changed.json"
    for near, far, phasor in [([1, 3], [2, 4], 0), ([1, 2], [4, 3], -1000000)]:
        x["map"] = {"near": near, "far": far}
        scratch.write_text(json.dumps(x))
        rows = run(scratch)
        assert rows[0]["state"] == "mismatch"
        observed = rows[0]["observed"]
        assert isinstance(observed, dict)
        assert observed["sdd21"] == [[phasor, 1], [0, 1]]
