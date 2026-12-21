import csv
import io
import json
import subprocess
import sys


def command(format="json", limit="480"):
    return [
        sys.executable,
        "-m",
        "oma.pilot_run_sheet_io",
        "example",
        "--first",
        "copper",
        "--pairs",
        "1",
        "--window-s",
        "30",
        "--setup-s",
        "45",
        "--copper-to-fiber-s",
        "15",
        "--fiber-to-copper-s",
        "25",
        "--same-medium-gap-s",
        "10",
        "--between-blocks-s",
        "30",
        "--session-limit-s",
        limit,
        "--format",
        format,
    ]


def test_json_and_operator_csv_agree_without_fabricating_actual_rows():
    plan = json.loads(subprocess.check_output(command(), text=True))
    csv_data = subprocess.check_output(command("csv"), text=True)
    rows = list(csv.DictReader(io.StringIO(csv_data)))
    assert plan["classification"] == "planned_only"
    assert plan["unallocated_us"] == 45_000_000
    assert [r["planned_run_id"] for r in rows] == [r["run_id"] for r in plan["slots"]]
    assert [int(r["planned_end_offset_us"]) for r in rows] == [
        r["planned_end_us"] for r in plan["slots"]
    ]
    assert all(
        row[key] == ""
        for row in rows
        for key in ("actual_start_us", "actual_end_us", "actual_capture_id", "outcome_or_reason")
    )


def test_too_short_csv_produces_no_partial_run_sheet():
    result = subprocess.run(command("csv", "434"), capture_output=True, check=False, text=True)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "complete planned roster needs 435000000" in result.stderr
