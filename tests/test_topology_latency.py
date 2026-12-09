"""Unavailable hop timing must not become a zero-latency route."""

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from oma.analysis import run
from oma.config import load
from oma.topology import Flow, analyze, make_topology

SCENARIO = Path(__file__).resolve().parents[1] / "scenarios/short-electrical.yaml"


@pytest.mark.parametrize(
    "disabled",
    [{"failed": True}, {"loss_budget_db": 0}, {"availability": 0}, {"ber": 1}],
)
def test_unavailable_template_keeps_logical_path_without_latency(disabled):
    scenario = load(SCENARIO)
    link_id = scenario.topology["link_id"]
    scenario = replace(
        scenario,
        links={**scenario.links, link_id: replace(scenario.links[link_id], **disabled)},
    )
    route = run(scenario)["topology"]["routes"][0]
    assert route["path"] == ["n0", "n1"]
    assert route["delivered_bps"] == 0
    assert route["uncongested_latency_s"] is None


def test_zero_hop_latency_is_a_valid_input():
    graph = make_topology("point_to_point", 2)
    result = analyze(graph, [Flow("n0", "n1", 10)], 10, 0, 0, [])
    assert result["routes"][0]["uncongested_latency_s"] == 0


@pytest.mark.parametrize("invalid", [-1.0, float("inf"), float("nan")])
def test_invalid_numeric_hop_latency_rejected(invalid):
    with pytest.raises(ValueError, match="nonnegative"):
        analyze(make_topology("point_to_point", 2), [], 10, invalid, 0, [])


def test_cli_exports_unavailable_latency_as_json_null(tmp_path):
    data = yaml.safe_load(SCENARIO.read_text())
    data["links"]["cpu-gpu"]["parameters"]["failed"] = True
    scenario = tmp_path / "failed.yaml"
    scenario.write_text(yaml.safe_dump(data))
    output = tmp_path / "results"
    process = subprocess.run(
        [sys.executable, "-m", "oma.cli", "run", str(scenario), "--output", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode == 0, process.stderr
    report = json.loads((output / "short-electrical.json").read_text())
    assert report["topology"]["routes"][0]["uncongested_latency_s"] is None
