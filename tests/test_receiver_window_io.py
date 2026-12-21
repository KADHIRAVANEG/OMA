import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from oma.receiver_window_io import read_receipts

FIXTURE = Path("docs/research/fixtures/pilot-receiver-window-synthetic.csv")


def replay(*flags):
    args = [
        sys.executable,
        "-m",
        "oma.receiver_window_io",
        str(FIXTURE),
        "--capture",
        "synthetic-a",
        "--epoch",
        "synthetic-common",
        "--direction",
        "forward",
        "--start-us",
        "1000",
        "--end-us",
        "2000",
        "--first-seq",
        "100",
        "--end-seq",
        "106",
        "--useful-octets",
        "40",
        *flags,
    ]
    return json.loads(subprocess.check_output(args, text=True))


def test_cli_preserves_edge_uncertainty_and_never_qualifies_service():
    default = replay()
    complete = replay("--complete-capture")
    assert default["unique_payload_bits"] == [640, 1920]
    assert complete["unique_payload_bits"] == [640, 960]
    assert complete["service_qualified"] is False
    assert complete["edge_uncertain_records"] == 2
    assert complete["outside_records"] == 1


@pytest.mark.parametrize(
    "changed",
    [
        "other-session,forward,synthetic-common",
        "synthetic-a,reverse,synthetic-common",
        "synthetic-a,forward,other-epoch",
    ],
)
def test_mixed_scope_refused_not_filtered(changed):
    source = FIXTURE.read_text().replace("synthetic-a,forward,synthetic-common", changed, 1)
    with pytest.raises(ValueError, match="frozen capture scope"):
        read_receipts(
            io.StringIO(source),
            capture="synthetic-a",
            direction="forward",
            epoch="synthetic-common",
        )
