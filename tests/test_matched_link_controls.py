"""One-factor changes distinguish modeled power from loss-budget qualification."""

import json
import subprocess
import sys
from pathlib import Path

from oma.matched_link_controls import CONTROLS, screen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "benchmarks/matched-link-hypothetical.json"


def test_counterfactual_changes_are_one_factor():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))

    for control in CONTROLS:
        candidate = control.apply(config)
        assert {
            (key, field)
            for key in ("optical", "copper")
            for field in config[key]
            if candidate[key][field] != config[key][field]
        } == {(control.medium, control.field)}
        assert all(
            value == candidate[key] for key, value in config.items() if key != control.medium
        )
    assert config == json.loads(CONFIG.read_text(encoding="utf-8"))


def test_counterfactual_results_separate_loss_and_power():
    result = screen(json.loads(CONFIG.read_text(encoding="utf-8")))
    assert result["classification"] == "hypothetical_sensitivity"
    baseline, idle, loss = result["variants"]
    assert idle["change"] == {
        "field": "optical.idle_w",
        "baseline": [0.33, 0.38],
        "perturbed": [0.51, 0.56],
    }
    assert loss["change"] == {
        "field": "copper.fixed_loss_db",
        "baseline": [2.5, 3.5],
        "perturbed": [5.5, 6.5],
    }

    def full_load(variant, distance):
        return next(
            row
            for row in variant["cases"]
            if row["utilization_per_direction"] == 1 and row["distance_m"] == distance
        )

    def within(variant):
        return {
            row["distance_m"]
            for row in variant["cases"]
            if row["copper_budget_status"] == row["optical_budget_status"] == "within_budget"
        }

    original = full_load(baseline, 0.15)
    assert original["comparison"] == "optical_lower_throughout_bounds"
    assert original["strict_advantage_utilization_domains"]["optical_lower"]["lower"] == 0.55
    assert original["optical_minus_copper_power_w"] == {"lo": -0.52, "hi": -0.18}
    assert within(idle) == within(baseline) == {0.05, 0.15, 0.25}
    assert full_load(idle, 0.15)["strict_advantage_utilization_domains"]["optical_lower"] is None
    assert full_load(idle, 0.15)["optical_minus_copper_power_w"] == {"lo": -0.34, "hi": 0}
    assert full_load(idle, 0.15)["comparison"] == "no_strict_advantage_throughout_bounds"
    assert within(loss) == {0.05, 0.15}
    assert full_load(loss, 0.15) == original
    removed = full_load(loss, 0.25)
    assert removed["copper_budget_status"] == "uncertain"
    assert removed["comparison"] == "not_comparable"
    assert removed["optical_minus_copper_power_w"] is None


def test_source_only_counterfactual_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONPATH", str(ROOT / "src"))
    command = [sys.executable, "-B", "-S", "-P", "-m", "oma.matched_link_controls"]
    result = subprocess.run(
        [*command, str(CONFIG)],
        check=True,
        capture_output=True,
        cwd=tmp_path,
        text=True,
    )
    assert json.loads(result.stdout) == screen(json.loads(CONFIG.read_text(encoding="utf-8")))

    invalid = tmp_path / "duplicate.json"
    invalid.write_text(
        '{"classification": "measured", "classification": "hypothetical_sensitivity"}'
    )
    rejected = subprocess.run(
        [*command, str(invalid)],
        check=False,
        capture_output=True,
        cwd=tmp_path,
        text=True,
    )
    assert rejected.returncode == 2
    assert rejected.stdout == ""
    assert "duplicate configuration key" in rejected.stderr
