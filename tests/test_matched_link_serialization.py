"""Byte-level regression for the frozen hypothetical report on text-mode hosts."""

import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pytest

from oma import matched_link

CONFIG = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


@pytest.mark.parametrize(
    "output_format,expected_size,expected_digest",
    [
        ("json", 29001, "9c8179891332ad93c26bb77bd949290537eda73842381240dccd6734e4bdb19c"),
        ("csv", 5484, "fe2fe6369901fc717d24feabdda534f4f4f00dbfb284b46712b16dae4bae851e"),
    ],
)
def test_frozen_report_bytes_with_crlf_host_default(
    tmp_path, monkeypatch, output_format, expected_size, expected_digest
):
    """Emulate a host whose default text stream translates LF into CRLF."""

    def translating_file(**kwargs):
        if kwargs.get("newline") is None:
            kwargs["newline"] = "\r\n"
        return NamedTemporaryFile(**kwargs)

    monkeypatch.setattr(matched_link, "NamedTemporaryFile", translating_file)
    report = matched_link.run(json.loads(CONFIG.read_text(encoding="utf-8")))
    output = tmp_path / f"report.{output_format}"
    matched_link.write_report(output, report, output_format=output_format)
    data = output.read_bytes()
    assert b"\r\n" not in data
    assert len(data) == expected_size
    assert hashlib.sha256(data).hexdigest() == expected_digest
