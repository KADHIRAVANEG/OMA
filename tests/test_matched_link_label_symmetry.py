"""The comparative outcome must depend on parameters, not media labels."""

import json
from pathlib import Path

import pytest

from oma.matched_link import run


@pytest.mark.parametrize("load", [0.1, 0.5, 1])
def test_exchanging_eligible_media_reverses_delta_and_advantage(load):
    path = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"
    config = {
        **json.loads(path.read_text(encoding="utf-8")),
        "distance_m": [0.15],
        "utilization": [load],
    }
    copper, optical = config["copper"], config["optical"]
    first = run(config)["cases"][0]
    second = run({**config, "copper": optical, "optical": copper})["cases"][0]
    assert first["copper"] == second["optical"]
    assert first["optical"] == second["copper"]
    delta = first["optical_minus_copper_power_w"]
    assert second["optical_minus_copper_power_w"] == pytest.approx(
        {"lo": -delta["hi"], "hi": -delta["lo"]}
    )
    flip = {
        "copper_lower_throughout_bounds": "optical_lower_throughout_bounds",
        "optical_lower_throughout_bounds": "copper_lower_throughout_bounds",
        "no_strict_advantage_throughout_bounds": "no_strict_advantage_throughout_bounds",
    }
    assert second["comparison"] == flip[first["comparison"]]
    domains = first["strict_advantage_utilization_domains"]
    assert second["strict_advantage_utilization_domains"] == {
        "optical_lower": domains["copper_lower"],
        "copper_lower": domains["optical_lower"],
    }
