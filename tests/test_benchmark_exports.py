"""Benchmark output names must not collide with valid scenario exports."""

import json
import subprocess
import sys
from pathlib import Path

import yaml

from oma.cli import break_even_filename

ROOT = Path(__file__).resolve().parents[1]


def write_scenario(path: Path, template: str, name: str) -> None:
    data = yaml.safe_load((ROOT / "scenarios" / template).read_text())
    data["name"] = name
    path.write_text(yaml.safe_dump(data))


def benchmark(scenarios: Path, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "oma.cli", "benchmark", str(scenarios), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_benchmark_preserves_scenario_named_like_summary(tmp_path: Path) -> None:
    scenarios = tmp_path / "scenarios"
    scenarios.mkdir()
    write_scenario(scenarios / "a.yaml", "short-electrical.yaml", "break-even")
    write_scenario(scenarios / "b.yaml", "short-optical.yaml", "BREAK-EVEN-SUMMARY")
    output = tmp_path / "outputs"
    result = benchmark(scenarios, output)

    assert result.returncode == 0, result.stderr
    for name in ("break-even", "BREAK-EVEN-SUMMARY"):
        assert json.loads((output / f"{name}.json").read_text())["scenario"] == name
    summary = output / "break-even-summary-2.json"
    assert "first_qualifying_distance_m" in json.loads(summary.read_text())
    assert str(summary) in result.stdout


def test_case_only_duplicate_names_fail_before_writing(tmp_path: Path) -> None:
    scenarios = tmp_path / "scenarios"
    scenarios.mkdir()
    write_scenario(scenarios / "a.yaml", "short-electrical.yaml", "case")
    write_scenario(scenarios / "b.yaml", "short-optical.yaml", "CASE")
    output = tmp_path / "outputs"
    result = benchmark(scenarios, output)

    assert result.returncode == 2
    assert "unique ignoring case" in result.stderr
    assert not output.exists()


def test_default_summary_name_is_unchanged() -> None:
    assert break_even_filename({"example"}) == "break-even.json"
