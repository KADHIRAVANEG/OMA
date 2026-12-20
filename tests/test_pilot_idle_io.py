import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_idle_io import replay


@pytest.mark.parametrize(
    "schema,evidence", [(True, "synthetic"), (2, "synthetic"), (1, "measured")]
)
def test_replay_requires_synthetic_schema(schema: object, evidence: str) -> None:
    with pytest.raises(ValueError, match="integer|synthetic"):
        replay(dict(schema=schema, evidence=evidence, window=None, links=[], workload=None))


def test_fixture_distinguishes_linked_idle_loss_of_coverage_and_offered_traffic(
    tmp_path: Path,
) -> None:
    source = Path("docs/research/pilot-idle-synthetic.json")
    p = tmp_path / "case.json"

    def command(file: Path) -> str:
        result = subprocess.run(
            [sys.executable, "-m", "oma.pilot_idle_io", str(file)],
            check=True,
            capture_output=True,
            text=True,
        )
        return str(json.loads(result.stdout)["state"])

    assert command(source) == "qualified_linked_idle"
    case = json.loads(source.read_text())
    case["links"][1]["end_us"] = [199, 210]
    p.write_text(json.dumps(case))
    assert command(p) == "unresolved"
    case["workload"]["offered_ba_b"] = 1
    p.write_text(json.dumps(case))
    assert command(p) == "not_linked_idle"
