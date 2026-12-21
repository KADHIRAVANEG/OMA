import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import PilotFrame
from oma.pilot_receipt_bundle import (
    RAW_NAME,
    REPORT_NAME,
    RawObservation,
    ReceiptScope,
    replay_bundle,
    write_bundle,
)

_SCOPE = ReceiptScope("synthetic-01", "forward", "synthetic-clock", 7, 2)


def _sample() -> tuple[RawObservation, ...]:
    frame = PilotFrame(7, 100, b"test").encode()
    return (
        RawObservation(TimeBounds(7, 8), frame, "one_datagram"),
        RawObservation(TimeBounds(8, 9), frame, "truncated"),
    )


def test_roundtrip_retains_exclusions_and_declared_identity(tmp_path: Path) -> None:
    directory = tmp_path / "one"
    report = write_bundle(directory, _SCOPE, _sample())
    replay = replay_bundle(directory)
    assert replay.scope == _SCOPE
    assert replay.writer == report
    assert (report.observed, report.written, report.truncated) == (2, 1, 1)
    assert replay.csv.splitlines()[1] == "synthetic-01,forward,synthetic-clock,7,8,100,4,pass"
    with pytest.raises(FileExistsError):
        write_bundle(directory, _SCOPE, _sample())
    assert replay_bundle(directory) == replay


def test_interrupted_observations_are_not_replayable_as_a_bundle(tmp_path: Path) -> None:
    directory = tmp_path / "failed"

    def bad() -> Iterator[RawObservation]:
        yield _sample()[0]
        raise OSError("synthetic input adapter failure")

    with pytest.raises(OSError, match="input adapter"):
        write_bundle(directory, _SCOPE, bad())
    assert (directory / RAW_NAME).is_file()
    assert not (directory / REPORT_NAME).exists()
    with pytest.raises(FileNotFoundError):
        replay_bundle(directory)


def test_same_size_replacement_of_raw_file_is_refused(tmp_path: Path) -> None:
    directory = tmp_path / "test"
    write_bundle(directory, _SCOPE, _sample())
    raw = directory / RAW_NAME
    data = raw.read_bytes()
    modified = data.replace(b",7,8,", b",7,9,")
    assert modified != data and len(modified) == len(data)
    raw.write_bytes(modified)
    with pytest.raises(ValueError, match="do not match writer report"):
        replay_bundle(directory)


def test_syntactically_coherent_report_must_match_file_rows(tmp_path: Path) -> None:
    directory = tmp_path / "test"
    write_bundle(directory, _SCOPE, _sample())
    path = directory / REPORT_NAME
    report = json.loads(path.read_text())
    report["writer"]["written"] = 2
    report["writer"]["truncated"] = 0
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="row count"):
        replay_bundle(directory)


def test_cli_rejects_a_swapped_whole_bundle(tmp_path: Path) -> None:
    expected = tmp_path / "right"
    other = tmp_path / "wrong"
    write_bundle(expected, _SCOPE, _sample())
    write_bundle(other, ReceiptScope("synthetic-02", "forward", "synthetic-clock", 7, 2), _sample())
    identity = [
        "--capture",
        "synthetic-01",
        "--direction",
        "forward",
        "--epoch",
        "synthetic-clock",
        "--stream-id",
        "7",
    ]
    command = [sys.executable, "-m", "oma.pilot_receipt_bundle_io"]
    good = subprocess.run(
        [*command, str(expected), *identity], capture_output=True, check=True, text=True
    )
    assert "synthetic-01,forward,synthetic-clock,7,8,100,4,pass" in good.stdout
    bad = subprocess.run(
        [*command, str(other), *identity], capture_output=True, check=False, text=True
    )
    assert bad.returncode == 2
    assert not bad.stdout
    assert "independent replay plan" in bad.stderr


def test_failed_report_publication_does_not_expose_a_complete_bundle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "no-report"

    def fail_rename(self: Path, target: Path) -> Path:
        assert self.name == REPORT_NAME + ".pending"
        assert target.name == REPORT_NAME
        raise OSError("synthetic report rename failure")

    monkeypatch.setattr(Path, "rename", fail_rename)
    with pytest.raises(OSError, match="report rename failure"):
        write_bundle(directory, _SCOPE, _sample())
    assert (directory / RAW_NAME).is_file()
    assert (directory / (REPORT_NAME + ".pending")).is_file()
    with pytest.raises(FileNotFoundError):
        replay_bundle(directory)
