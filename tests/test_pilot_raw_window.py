import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.pilot_frame import PilotFrame, local_duplex_payload
from oma.pilot_frame_io import iter_raw_receipts, normalize
from oma.receiver_window_io import read_receipts

HEADER = "capture,direction,epoch,arrival_lo_us,arrival_hi_us,datagram_hex\n"


def row(seq: int, payload: bytes, *, epoch: str = "e") -> str:
    return f"local,reverse,{epoch},5,6,{PilotFrame(18, seq, payload).encode().hex()}\n"


def command(path: Path) -> list[str]:
    return [
        sys.executable,
        "-m",
        "oma.pilot_raw_window",
        str(path),
        "--capture",
        "local",
        "--direction",
        "reverse",
        "--epoch",
        "e",
        "--stream-id",
        "18",
        "--max-rows",
        "4",
        "--first-seq",
        "0",
        "--end-seq",
        "2",
        "--useful-octets",
        "4",
        "--start-us",
        "0",
        "--end-us",
        "20",
        "--bitmap-budget-bytes",
        "2",
    ]


def test_stream_matches_existing_normalized_path() -> None:
    data = HEADER + row(0, b"test") + row(0, b"test")
    scope = dict(capture="local", direction="reverse", epoch="e")
    converted = normalize(io.StringIO(data), **scope, stream_id=18, max_rows=2)
    streamed = tuple(iter_raw_receipts(io.StringIO(data), **scope, stream_id=18, max_rows=2))
    assert streamed == read_receipts(io.StringIO(converted), **scope)


def test_streaming_cli_filters_payload_and_does_not_claim_complete(tmp_path: Path) -> None:
    path = tmp_path / "capture.csv"
    valid = local_duplex_payload(18, 0, 4)
    bad = local_duplex_payload(18, 1, 4)
    bad = bytes([bad[0] ^ 1]) + bad[1:]
    path.write_text(HEADER + row(0, valid) + row(1, bad) + row(0, valid))
    default = json.loads(subprocess.check_output(command(path)))
    strict = json.loads(subprocess.check_output([*command(path), "--local-duplex"]))
    assert default["unique_payload_bits"] == [64, 64]
    assert strict["unique_payload_bits"] == [32, 64]
    assert strict["capture_complete"] is strict["service_qualified"] is False


@pytest.mark.parametrize("tail", [row(0, b"test") * 4, row(1, b"test", epoch="foreign")])
def test_late_error_never_publishes_partial_result(tmp_path: Path, tail: str) -> None:
    path = tmp_path / "capture.csv"
    path.write_text(HEADER + row(0, b"test") + tail)
    result = subprocess.run(command(path), capture_output=True, check=False)
    assert result.returncode == 2
    assert result.stdout == b""
