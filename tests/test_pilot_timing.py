"""Bench timing CLI fixtures, with no observed hardware data."""

import io
import json

import pytest

from oma.pilot_drift import US_PER_MINUTE
from oma.pilot_timing import main, read_windows

HEADER = "run_id,medium,start_us,end_us\n"


def test_cli_reports_exact_moments_and_unknown_drift(tmp_path, capsys):
    order = ("copper", "fiber", "fiber", "copper", "fiber", "copper", "copper", "fiber")
    path = tmp_path / "timing.csv"
    path.write_text(
        HEADER
        + "".join(
            f"r{i},{medium},{i * 10 * US_PER_MINUTE},{(i * 10 + 2) * US_PER_MINUTE}\n"
            for i, medium in enumerate(order)
        )
    )
    args = [str(path), "--origin-us", str(US_PER_MINUTE), "--first", "copper"]
    assert main(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["fiber_minus_copper_mean_minutes"] == "0"
    assert report["fiber_minus_copper_mean_minutes_squared"] == "0"
    assert report["shared_additive_drift_bound_mw"] is None
    assert main([*args, "--linear-limit", "12", "--quadratic-limit", "0.1"]) == 0
    assert json.loads(capsys.readouterr().out)["shared_additive_drift_bound_mw"] == "0"


@pytest.mark.parametrize(
    "text,reason",
    [
        ("run_id,start_us,medium,end_us\n", "header"),
        (HEADER + "r1,copper,1,2,extra\n", "four fields"),
        (HEADER + "r1,unknown,1,2\n", "medium"),
        (HEADER + "r1,fiber,1,1\n", "start must precede"),
    ],
)
def test_bad_csv_reports_the_schema_problem(text, reason):
    with pytest.raises(ValueError, match=reason):
        read_windows(io.StringIO(text))


def test_cli_invalid_coefficient_gives_usage_error_not_traceback(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["unused.csv", "--origin-us", "0", "--first", "copper", "--linear-limit", "1/0"])
    assert raised.value.code == 2
    assert "expected an exact numeric coefficient" in capsys.readouterr().err
