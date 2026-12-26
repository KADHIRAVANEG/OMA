"""A YAML scenario must have a single explicit value for each assumption."""

import subprocess
import sys
from pathlib import Path

import pytest

from oma.config import load

BASE = Path(__file__).resolve().parents[1] / "scenarios/short-optical.yaml"


@pytest.mark.parametrize(
    "needle,insertion",
    [
        ("name: short-optical", "name: other\n"),
        ("  classification:", "  classification: published_reference\n"),
        ("  rationale:", "  rationale: superseded\n"),
        ("      loss_budget_db:", "      loss_budget_db: 0\n"),
        ("      loss_budget_db:", '      "loss_budget_db": 0\n'),
        ("  cpu-gpu:", "  cpu-gpu: {}\n"),
        ("  link_id:", "  link_id: unknown\n"),
        ("    demand_bps:", "    demand_bps: 0\n"),
    ],
)
def test_duplicate_assumptions_are_rejected(tmp_path, needle, insertion):
    raw = BASE.read_text()
    assert needle in raw
    path = tmp_path / "duplicate.yaml"
    path.write_text(raw.replace(needle, insertion + needle, 1))
    with pytest.raises(ValueError, match="duplicate scenario field"):
        load(path)


def test_inherited_assumptions_are_rejected(tmp_path):
    raw = BASE.read_text()
    path = tmp_path / "merge.yaml"
    path.write_text(
        raw.replace(
            "      loss_budget_db:", "      <<: {loss_budget_db: 0}\n      loss_budget_db:", 1
        )
    )
    with pytest.raises(ValueError, match="YAML merge keys"):
        load(path)


def test_unknown_object_tag_remains_rejected(tmp_path):
    raw = BASE.read_text()
    path = tmp_path / "unsafe.yaml"
    path.write_text(raw.replace("name: short-optical", "name: !!python/name:builtins.str"))
    with pytest.raises(ValueError):
        load(path)


def test_ordinary_explicit_scenario_retains_original_budget():
    assert load(BASE).links["cpu-gpu"].loss_budget_db == 10


def test_cli_rejects_duplicate_budget_without_exporting(tmp_path):
    path = tmp_path / "ambiguous.yaml"
    path.write_text(
        BASE.read_text().replace(
            "      loss_budget_db:", "      loss_budget_db: 0\n      loss_budget_db:", 1
        )
    )
    output = tmp_path / "output"
    result = subprocess.run(
        [sys.executable, "-m", "oma.cli", "run", str(path), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "duplicate scenario field: 'loss_budget_db'" in result.stderr
    assert not output.exists()
