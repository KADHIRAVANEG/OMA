import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.meter_display_io import normalize

FIXTURE = Path("docs/research/fixtures/pilot-meter-display-synthetic.json")


def load_fixture():
    return json.loads(FIXTURE.read_bytes())


def test_display_only_result_replays_via_cli():
    command = [sys.executable, "-m", "oma.meter_display_io", str(FIXTURE)]
    result = json.loads(subprocess.check_output(command, text=True))
    assert result["status"] == "display_rounding_only"
    assert result["qualified_energy"] is None
    assert result["display_only_uj"] == [4_748_400_000, 4_755_600_000]
    assert result["source_rows"][1]["reading"] == "2.550E3"


def test_unknown_continuity_withholds_even_display_difference():
    data = load_fixture()
    data["continuity_witness"] = None
    result = normalize(json.dumps(data).encode())
    assert result["display_only_uj"] is None
    assert result["status"] == "continuity_unverified"


@pytest.mark.parametrize(
    "field,value",
    [
        ("epoch", "after-reset"),
        ("channel", "different-ac-input"),
        ("time_us", 599_999_999),
        ("reading", "100"),
        ("reading", 2550),
        ("reading", "2.550e99"),
        ("reading", "2,550"),
        ("unit", "VAh"),
        ("unit", "W"),
    ],
)
def test_unmatched_counter_endpoint_and_ambiguous_export_refused(field, value):
    data = load_fixture()
    data["stop"][field] = value
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())


def test_duplicate_nested_unit_refused():
    raw = FIXTURE.read_bytes().replace(b'"unit": "Wh"', b'"unit": "Wh", "unit": "mWh"')
    with pytest.raises(ValueError, match="duplicate"):
        normalize(raw)
