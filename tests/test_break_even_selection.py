"""CLI comparison attribution and explicit reproducible selection."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def three_scenarios(tmp_path):
    directory = tmp_path / "scenarios"
    directory.mkdir()
    for name, kind, power, filename in [
        ("copper", "electrical", 2, "10-copper.yaml"),
        ("optical-low", "optical", 1, "20-low.yaml"),
        ("optical-high", "optical", 3, "30-high.yaml"),
    ]:
        data = yaml.safe_load((ROOT / "scenarios" / f"short-{kind}.yaml").read_text())
        data["name"] = name
        data["links"]["cpu-gpu"]["parameters"].update(
            rate_bps=1e9,
            channels=1,
            attenuation_db_per_m=0,
            coupling_loss_db=0,
            fixed_loss_db=0,
            loss_budget_db=1,
            protocol_efficiency=1,
            si_efficiency=1,
            active_power_w=power,
            idle_power_w=power,
            laser_power_w=0,
            equalization_power_w=0,
            utilization=1,
            ber=0,
            availability=1,
            retry_overhead_s=0,
            failed=False,
        )
        data["topology"]["flows"][0]["demand_bps"] = 1e9
        (directory / filename).write_text(yaml.safe_dump(data))
    return directory


def run_benchmark(directory, output, *selectors):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.cli",
            "benchmark",
            str(directory),
            "--output",
            str(output),
            *selectors,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def summary(directory, output, *selectors):
    result = run_benchmark(directory, output, *selectors)
    assert result.returncode == 0, result.stderr
    return json.loads((output / "break-even.json").read_text())


def test_explicit_pair_survives_rename_and_default_is_attributed(three_scenarios, tmp_path):
    d = three_scenarios
    before = sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir())
    default_before = summary(d, tmp_path / "default-before")
    assert default_before["first_qualifying_distance_m"] == 0.0
    assert default_before["selection_policy"] == "sorted_filename_then_link_mapping_order"
    assert default_before["comparison_sources"]["optical"] == {
        "scenario": "optical-low",
        "link_id": "cpu-gpu",
        "filename": "20-low.yaml",
    }
    explicit = ("--electrical", "copper", "cpu-gpu", "--optical", "optical-low", "cpu-gpu")
    before_summary = summary(d, tmp_path / "explicit-before", *explicit)
    (d / "30-high.yaml").rename(d / "05-high.yaml")
    assert before == sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir())
    default_after = summary(d, tmp_path / "default-after")
    assert default_after["first_qualifying_distance_m"] is None
    assert default_after["comparison_sources"]["optical"]["scenario"] == "optical-high"
    after_summary = summary(d, tmp_path / "explicit-after", *explicit)
    assert before_summary == after_summary
    assert after_summary["first_qualifying_distance_m"] == 0.0
    assert after_summary["selection_policy"] == "explicit_scenario_and_link_ids"
    assert after_summary["comparison_sources"]["electrical"] == {
        "scenario": "copper",
        "link_id": "cpu-gpu",
        "filename": "10-copper.yaml",
    }


@pytest.mark.parametrize(
    "flags,reason",
    [
        (("--electrical", "copper", "cpu-gpu"), "both"),
        (("--optical", "optical-low", "cpu-gpu"), "both"),
        (("--electrical", "absent", "cpu-gpu", "--optical", "optical-low", "cpu-gpu"), "unknown"),
        (("--electrical", "copper", "absent", "--optical", "optical-low", "cpu-gpu"), "unknown"),
        (
            ("--electrical", "optical-low", "cpu-gpu", "--optical", "optical-high", "cpu-gpu"),
            "wrong link kind",
        ),
        (
            ("--electrical", "copper", "cpu-gpu", "--optical", "copper", "cpu-gpu"),
            "wrong link kind",
        ),
        (("--electrical", "Copper", "cpu-gpu", "--optical", "optical-low", "cpu-gpu"), "unknown"),
    ],
)
def test_invalid_selectors_fail_before_writing(three_scenarios, tmp_path, flags, reason):
    output = tmp_path / "invalid"
    result = run_benchmark(three_scenarios, output, *flags)
    assert result.returncode == 2
    assert reason in result.stderr
    assert not output.exists()
