"""CLI regression checks for the CSV view of the matched-link benchmark."""

import csv
import json
import sys
from pathlib import Path

import pytest

from oma.matched_link import main


def benchmark() -> Path:
    return Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


def test_csv_matches_json_cases_and_preserves_withheld_values(tmp_path, monkeypatch):
    csv_path = tmp_path / "report.csv"
    json_path = tmp_path / "report.json"
    base = ["matched-link", str(benchmark())]
    monkeypatch.setattr(sys, "argv", [*base, "--output", str(json_path)])
    main()
    monkeypatch.setattr(sys, "argv", [*base, "--output", str(csv_path), "--format", "csv"])
    main()
    with csv_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    report = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(rows) == len(report["cases"]) == 20
    for row, case in zip(rows, report["cases"], strict=True):
        assert row["classification"] == "hypothetical_sensitivity"
        assert int(row["direction_rate_bps"]) == 32_000_000_000
        assert int(row["directions"]) == 2
        assert float(row["distance_m"]) == case["distance_m"]
        assert float(row["utilization_per_direction"]) == case["utilization_per_direction"]
        assert row["comparison"] == case["comparison"]
        for medium in ("copper", "optical"):
            assert row[f"{medium}_budget_status"] == case[medium]["budget_status"]
            ceiling = case[medium]["useful_ceiling_aggregate_bps"]
            cell = row[f"{medium}_useful_ceiling_aggregate_bps"]
            assert cell == ("" if ceiling is None else str(ceiling))
            for metric in ("loss_margin_db", "provisioned_power_w", "energy_per_useful_bit_pj"):
                bounds = case[medium][metric]
                for endpoint in ("lo", "hi"):
                    cell = row[f"{medium}_{metric}_{endpoint}"]
                    assert cell == ("" if bounds is None else str(bounds[endpoint]))
        delta = case["optical_minus_copper_power_w"]
        for endpoint in ("lo", "hi"):
            cell = row[f"optical_minus_copper_power_w_{endpoint}"]
            assert cell == ("" if delta is None else str(delta[endpoint]))
    assert float(rows[0]["copper_useful_ceiling_aggregate_bps"]) == 0
    assert rows[0]["copper_energy_per_useful_bit_pj_lo"] == ""


def test_csv_refuses_input_as_output(tmp_path, monkeypatch, capsys):
    config = tmp_path / "input.json"
    original = benchmark().read_bytes()
    config.write_bytes(original)
    monkeypatch.setattr(
        sys, "argv", ["matched-link", str(config), "--output", str(config), "--format", "csv"]
    )
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert "output must not refer to the input configuration" in capsys.readouterr().err
    assert config.read_bytes() == original
