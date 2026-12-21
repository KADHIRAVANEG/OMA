import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_baseline_io import replay


@pytest.mark.parametrize("v,e", [(True, "synthetic"), (2, "synthetic"), (1, "measured")])
def test_synthetic_only_replay(v: object, e: str) -> None:
    with pytest.raises(ValueError, match="synthetic schema"):
        replay(dict(schema=v, evidence=e, design=None, slots=[], paths=[], idle=[], meters=[]))


def test_replay_withholds_contrast_on_internally_consistent_stale_idle(tmp_path: Path) -> None:
    p = Path("docs/research/pilot-baseline-synthetic.json")
    for path, expected in [
        (p, {"lower": -100000, "upper": -50000}),
        (tmp_path / "stale.json", None),
    ]:
        if expected is None:
            data = json.loads(p.read_text())
            stale = data["idle"][1]
            stale["window"]["span_us"] = [50, 60]
            stale["workload"]["span_us"] = [50, 60]
            for row in stale["links"]:
                row.update(start_us=[50, 50], end_us=[60, 60])
            path.write_text(json.dumps(data))
        run = subprocess.run(
            [sys.executable, "-m", "oma.pilot_baseline_io", str(path)],
            check=True,
            capture_output=True,
            text=True,
        )
        assert json.loads(run.stdout)["fiber_minus_copper_uw"] == expected
