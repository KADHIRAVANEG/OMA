"""Read back the blank CM5 operator record without an optional PDF dependency."""

import base64
import re
import zlib
from pathlib import Path

import pytest

from oma.cm5_orientation import MOUNTS

ROOT = Path(__file__).resolve().parents[1]


def test_operator_record_has_only_stock_mounts_and_no_entered_measurements():
    blob = (ROOT / "docs/mechanical/OMA-CM5-R2-FIT-RECORD.pdf").read_bytes()
    assert len(re.findall(rb"/Type /Page\b", blob)) == 1
    page = re.search(rb"/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]", blob)
    assert page is not None
    assert [float(value) * 25.4 / 72 for value in page.groups()] == pytest.approx([297, 210])
    stream = re.search(rb"stream\r?\n(.*?)endstream", blob, re.S)
    assert stream is not None
    content = zlib.decompress(base64.a85decode(stream[1].strip(), adobe=True)).decode("ascii")
    # Only labels are rendered in the four measurement rows; all measurement cells are blank.
    table_rows = re.findall(r"BT 1 0 0 1 ([\d.]+) ([\d.]+) Tm \((.*?)\) Tj", content)
    measured_rows = [(x, label) for x, y, label in table_rows if 72 < float(y) < 120]
    assert measured_rows == [
        ("17", f"{m.paper_id}/{m.vendor_id}") for m in MOUNTS if m.chassis_mount
    ]
    assert "/AcroForm" not in blob.decode("latin1")
    assert len(re.findall(r"n (111|129|146) [\d.]+ 3 3 re S", content)) == 12
    for field in (
        "Hole outer",
        "diam upper",
        "Shaft diam",
        "radial err",
        "Form / measurement evidence ID",
        "Unknown numeric fields stay blank",
        "Not checked",
        "Even no obstruction is not proof of fit",
    ):
        assert field in content
