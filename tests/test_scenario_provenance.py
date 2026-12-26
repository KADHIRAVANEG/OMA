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


@pytest.mark.parametrize(
    "invalid", [True, False, "1", [], {}, None, float("nan"), float("inf"), -1]
)
def test_flow_requires_an_actual_nonnegative_rate(invalid):
    from oma.topology import Flow

    with pytest.raises(ValueError, match="flow demand"):
        Flow("n0", "n1", invalid)


@pytest.mark.parametrize("valid", [0, 1, 0.5, 1e9])
def test_numeric_flow_rates_keep_their_meaning(valid):
    from oma.topology import Flow, analyze, make_topology

    row = analyze(make_topology("point_to_point", 2), [Flow("n0", "n1", valid)], 1e10, 0, 0, [])[
        "routes"
    ][0]
    assert row["demand_bps"] == valid
    assert row["delivered_bps"] == valid


@pytest.mark.parametrize("token", ["on", "off", "true", "false", '"1"'])
def test_yaml_boolean_or_quoted_rate_is_rejected(tmp_path, token):
    import re

    path = tmp_path / "typed.yaml"
    raw = BASE.read_text()
    path.write_text(re.sub(r"(?m)^(\s*demand_bps:).*$", r"\g<1> " + token, raw, count=1))
    with pytest.raises(ValueError, match="flow demand"):
        load(path)


@pytest.mark.parametrize("key", ["rationale", "source"])
@pytest.mark.parametrize("invalid", [True, 1, ["text"], {"text": 1}, "", "   ", None])
def test_published_reference_requires_textual_provenance(tmp_path, key, invalid):
    import yaml

    doc = yaml.safe_load(BASE.read_text())
    doc["provenance"]["classification"] = "published_reference"
    doc["provenance"]["source"] = "An explicit bibliographic source"
    doc["provenance"][key] = invalid
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(doc))
    with pytest.raises(ValueError, match="provenance|source"):
        load(path)


def test_published_reference_text_and_real_failed_boolean_remain_valid(tmp_path):
    import yaml

    doc = yaml.safe_load(BASE.read_text())
    doc["provenance"]["classification"] = "published_reference"
    doc["provenance"]["source"] = "An explicit bibliographic source"
    path = tmp_path / "valid.yaml"
    path.write_text(yaml.safe_dump(doc))
    scenario = load(path)
    assert scenario.provenance["source"] == "An explicit bibliographic source"
    assert scenario.links["cpu-gpu"].failed is False


def test_cli_refuses_boolean_rate_before_writing_outputs(tmp_path):
    import re

    path = tmp_path / "boolean.yaml"
    path.write_text(re.sub(r"(?m)^(\s*demand_bps:).*$", r"\g<1> on", BASE.read_text(), count=1))
    output = tmp_path / "output"
    result = subprocess.run(
        [sys.executable, "-m", "oma.cli", "run", str(path), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "flow demand" in result.stderr
    assert not output.exists()
