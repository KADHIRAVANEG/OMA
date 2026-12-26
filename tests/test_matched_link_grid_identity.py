"""An audit count must correspond to distinct deterministic sweep coordinates."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.matched_link import run
from oma.matched_link_audit import verify

FIXTURE = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


@pytest.fixture
def config():
    return json.loads(FIXTURE.read_text())


@pytest.mark.parametrize(
    "axis,values",
    [
        ("distance_m", [0.05, 0.05]),
        ("distance_m", [0, -0.0]),
        ("distance_m", [2**53, 2**53 + 1]),
        ("utilization", [0.2, 0.2]),
        ("utilization", [0, 0.0]),
        ("utilization", [1, 1.0]),
    ],
)
def test_repeated_modeled_axis_is_rejected(config, axis, values):
    config[axis] = values
    with pytest.raises(ValueError, match=f"{axis} must contain distinct modeled coordinates"):
        run(config)


def test_distinct_unsorted_axes_keep_cartesian_order(config):
    config.update(distance_m=[0.15, 0.05], utilization=[1, 0.25, 0])
    rows = run(config)["cases"]
    assert [(row["distance_m"], row["utilization_per_direction"]) for row in rows] == [
        (distance, utilization) for distance in [0.15, 0.05] for utilization in [1, 0.25, 0]
    ]


def test_legacy_duplicated_report_cannot_certify_repeated_cases(config, tmp_path):
    config.update(distance_m=[0.05], utilization=[0.2])
    unique = run(config)
    config.update(distance_m=[0.05, 0.05], utilization=[0.2, 0.2])
    old = {**unique, "assumptions": config, "cases": unique["cases"] * 4}
    fixture = tmp_path / "repeated.json"
    output = tmp_path / "retained.json"
    fixture.write_text(json.dumps(config))
    output.write_text(json.dumps(old))
    retained = output.read_bytes()
    with pytest.raises(ValueError, match="distinct modeled coordinates"):
        verify(fixture.read_bytes(), retained)
    command = [
        sys.executable,
        "-m",
        "oma.matched_link",
        str(fixture),
        "--output",
        str(output),
    ]
    for format_name in ["json", "csv"]:
        result = subprocess.run(
            command + ["--format", format_name], capture_output=True, text=True, check=False
        )
        assert result.returncode == 2
        assert "distinct modeled coordinates" in result.stderr
        assert output.read_bytes() == retained
