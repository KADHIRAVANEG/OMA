"""Do not mix comparison artifacts from different input rosters."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def invoke(command, source, output):
    return subprocess.run(
        [sys.executable, "-m", "oma.cli", command, str(source), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )


def snapshot(directory):
    return {
        file.relative_to(directory): file.read_bytes()
        for file in directory.rglob("*")
        if file.is_file()
    }


def test_reduced_roster_cannot_reuse_old_comparison_bundle(tmp_path):
    scenarios = tmp_path / "inputs"
    scenarios.mkdir()
    for medium in ("electrical", "optical"):
        filename = f"short-{medium}.yaml"
        shutil.copyfile(ROOT / "scenarios" / filename, scenarios / filename)
    prior = tmp_path / "prior"
    first = invoke("benchmark", scenarios, prior)
    assert first.returncode == 0, first.stderr
    before = snapshot(prior)
    assert Path("break-even.json") in before
    assert Path("short-optical.json") in before

    (scenarios / "short-optical.yaml").unlink()
    refused = invoke("benchmark", scenarios, prior)
    assert refused.returncode == 2
    assert "output directory is not empty" in refused.stderr
    assert snapshot(prior) == before

    next_run = tmp_path / "next"
    next_run.mkdir()
    fresh = invoke("benchmark", scenarios, next_run)
    assert fresh.returncode == 0, fresh.stderr
    assert not (next_run / "break-even.json").exists()
    assert not (next_run / "short-optical.json").exists()
    assert (next_run / "short-electrical.json").is_file()
    assert "short-optical" not in (next_run / "links.csv").read_text()


@pytest.mark.parametrize("entry", ["notes.txt", ".hidden", "plots"])
def test_single_run_preserves_other_contents(tmp_path, entry):
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / entry
    if entry == "plots":
        sentinel.mkdir()
    else:
        sentinel.write_text("prior evidence")
    before = snapshot(output)
    result = invoke("run", ROOT / "scenarios/short-optical.yaml", output)
    assert result.returncode == 2
    assert "output directory is not empty" in result.stderr
    assert sentinel.exists()
    assert snapshot(output) == before
    assert sorted(p.name for p in output.iterdir()) == [entry]
