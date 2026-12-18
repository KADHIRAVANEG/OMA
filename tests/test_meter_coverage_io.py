"""Replay exact input bytes with explicit integrated-energy units."""

import hashlib
import io
import json

import pytest

from oma.meter_coverage_io import main, read_bins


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
