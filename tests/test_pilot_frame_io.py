import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_frame import PilotFrame
from oma.pilot_frame_io import normalize
from oma.receiver_window_io import read_receipts

_HEADER = "capture,direction,epoch,arrival_lo_us,arrival_hi_us,datagram_hex\n"


def _row(seq: int, *, stream: int = 7, broken: bool = False) -> str:
    data = PilotFrame(stream, seq, b"test").encode()
    if broken:
        data = data[:-1] + bytes([data[-1] ^ 1])
    return f"c,reverse,e,100,101,{data.hex()}\n"


def _convert(rows: str, limit: int = 10) -> str:
    return normalize(
        io.StringIO(_HEADER + rows),
        capture="c",
        direction="reverse",
        epoch="e",
        stream_id=7,
        max_rows=limit,
    )


def test_reuses_auditor_columns_and_retains_bad_or_duplicate_rows() -> None:
    output = _convert(_row(100) + _row(100) + _row(101, broken=True))
    receipts = read_receipts(io.StringIO(output), capture="c", direction="reverse", epoch="e")
    assert len(receipts) == 3
    assert "c,reverse,e,100,101,100,4,pass" in output
    assert "c,reverse,e,100,101,101,4,fail" in output


def test_rejects_mixed_stream_and_wrong_time_scope() -> None:
    with pytest.raises(ValueError, match="raw record 2.*declared frame version and stream"):
        _convert(_row(101) + _row(102, stream=8))
    with pytest.raises(ValueError, match="capture scope"):
        _convert(_row(100).replace(",e,", ",other,"))
    with pytest.raises(ValueError, match="time bounds"):
        _convert(_row(100).replace(",100,101,", ",101,100,"))


def test_row_budget_and_invalid_hex_reject_entire_export() -> None:
    with pytest.raises(ValueError, match="row limit"):
        _convert(_row(100) * 2, 1)
    with pytest.raises(ValueError, match="contiguous byte-pair"):
        _convert("c,reverse,e,100,101,12 34\n")


def test_documented_offline_replay(tmp_path: Path) -> None:
    fixture = Path(__file__).parents[1] / "docs/research/fixtures/pilot-frame-synthetic.csv"
    identity = ["--capture", "synthetic", "--direction", "forward", "--epoch", "sim"]
    converted = subprocess.run(
        [
            sys.executable,
            "-m",
            "oma.pilot_frame_io",
            str(fixture),
            *identity,
            "--stream-id",
            "7",
            "--max-rows",
            "10",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    tmp = tmp_path / "normalized.csv"
    tmp.write_text(converted.stdout)
    command = [
        sys.executable,
        "-m",
        "oma.receiver_window_io",
        str(tmp),
        *identity,
        "--start-us",
        "1000",
        "--end-us",
        "2000",
        "--first-seq",
        "100",
        "--end-seq",
        "104",
        "--useful-octets",
        "4",
    ]
    for completeness, expected in [([], [32, 128]), (["--complete-capture"], [32, 64])]:
        report = subprocess.run(command + completeness, capture_output=True, text=True, check=True)
        output = json.loads(report.stdout)
        assert output["unique_payload_bits"] == expected
        assert output["service_qualified"] is False
