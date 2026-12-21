import json
import subprocess
import sys
from pathlib import Path


def _run(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "oma.pilot_storage_io", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_preserves_unknown_file_in_scope(tmp_path: Path) -> None:
    budget = tmp_path / "budget.json"
    budget.write_text(
        json.dumps(
            {
                "pools": [{"pool_id": "lab", "writable_bytes": 100, "reserve_bytes": 1}],
                "files": [
                    {
                        "file_id": "receiver",
                        "pool_id": "lab",
                        "fixed_bytes": 1,
                        "bytes_per_record_max": 2,
                        "records_max": None,
                    }
                ],
            }
        )
    )
    run = _run(budget)
    assert run.returncode == 0, run.stderr
    output = json.loads(run.stdout)
    assert output["classification"] == "planning_only"
    assert output["pools"][0]["status"] == "indeterminate"
    assert output["pools"][0]["unknown_files"] == ["receiver"]


def test_cli_rejects_duplicate_declarations(tmp_path: Path) -> None:
    budget = tmp_path / "budget.json"
    budget.write_text('{"pools": [], "pools": [], "files": []}')
    run = _run(budget)
    assert run.returncode == 2
    assert run.stdout == ""
    assert "duplicate input key" in run.stderr


def test_cli_rejects_non_string_ids(tmp_path: Path) -> None:
    budget = tmp_path / "budget.json"
    budget.write_text(
        '{"pools":[{"pool_id":null,"writable_bytes":1,"reserve_bytes":0}],"files":[]}'
    )
    run = _run(budget)
    assert run.returncode == 2
    assert "pool ID must be nonblank" in run.stderr
    assert "Traceback" not in run.stderr
