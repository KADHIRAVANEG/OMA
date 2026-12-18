"""Replay exact input bytes with explicit integrated-energy units."""

import hashlib
import io
import json
from pathlib import Path

import pytest

from oma.meter_coverage import MeterInterval, assess_coverage, total_energy
from oma.meter_coverage_io import main, read_bins
from oma.paired_link import IntegerBounds


def test_cli_keeps_gaps_and_does_not_substitute_point_power(tmp_path, capsys):
    csv_path = tmp_path / "meter.csv"
    csv_path.write_bytes(
        b"start_us,end_us,integrated_energy_lo_uj,integrated_energy_hi_uj\n0,9,72,74\n"
    )
    args = [str(csv_path), "--start-us", "0", "--end-us", "10"]
    assert main(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["input_sha256"] == hashlib.sha256(csv_path.read_bytes()).hexdigest()
    assert report["missing_us"] == 1 and report["total_energy_uj"] is None
    assert main([*args, "--gap-power-uw", "1000000", "2000000"]) == 0
    assert json.loads(capsys.readouterr().out)["total_energy_uj"] == {"lo": 73, "hi": 76}
    with pytest.raises(ValueError, match="explicit integrated energy"):
        read_bins(io.StringIO("timestamp_us,power_uw\n0,8000000\n"))


def test_documented_interior_gap_fixture_replays_exact_bounds():
    directory = Path(__file__).resolve().parents[1] / "docs" / "research" / "fixtures"
    observed = []
    window = MeterInterval(0, 600_000_000)
    for medium in ("copper", "fiber"):
        with (directory / f"pilot-meter-{medium}-synthetic.csv").open(newline="") as stream:
            coverage = assess_coverage(window, read_bins(stream))
        assert coverage.gaps == (MeterInterval(299_000_000, 301_000_000),)
        assert total_energy(coverage) is None
        observed.append(total_energy(coverage, missing_power_uw=IntegerBounds(0, 16_000_000)))
    assert observed == [
        IntegerBounds(4_784_000_000, 4_816_000_000),
        IntegerBounds(4_772_040_000, 4_804_040_000),
    ]
