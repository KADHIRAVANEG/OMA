"""Offline sensitivity, with no service or provenance inferred from energy bounds."""

import json

import pytest

from oma.energy_margin_io import analyze, main


def test_cli_preserves_exact_bounds_with_clear_evidence_scope(tmp_path, capsys):
    path = tmp_path / "fixture.json"
    data = {
        "schema": 1,
        "minimum_ppm": 50000,
        "minimum_pj_per_bit": "3",
        "blocks": [{"id": "first", "reference": [100, 102], "candidate": [93, 97]}],
    }
    path.write_text(json.dumps(data))
    assert main([str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["evidence"] == "sensitivity_of_supplied_bounds_only"
    assert report["blocks"][0]["both"] == "unresolved"
    assert report["descriptive_mean_savings_pj_per_bit"] == ["3", "9"]
    data["minimum_pj_per_bit"] = "1/0"
    with pytest.raises(ValueError, match="exact rational input"):
        analyze(json.dumps(data).encode())
