from binascii import crc_hqx
from io import BytesIO

import pytest

from oma.target_a_console import UINT32_MAX, check_capture, consecutive_reports, main, verify_record

_PREFIX = (
    b"ms=1000 frames=12 good=12 bits=0:6144 errors=0:0 gaps=0 reorder=0 "
    b"crc=0 hdr=0 uart=0 overrun=0 up=1 epoch=2 paused=1 txseq=12 rxq=0 "
    b"rxpending=0 resetrefused=0 diagfault=0 report="
)


def _seal(prefix: bytes) -> bytes:
    return prefix + b" linecrc=" + f"{crc_hqx(prefix, 0xFFFF):04x}".encode() + b"\n"


def _report(number: int) -> bytes:
    return _seal(_PREFIX + str(number).encode())


def test_crc_blocks_plausible_numeric_corruption() -> None:
    record = _report(10)
    assert verify_record(record)["bits"] == 6144
    tampered = record.replace(b"good=12", b"good=13")
    with pytest.raises(ValueError, match="CRC mismatch"):
        verify_record(tampered)


def test_ordinal_detects_internal_losses_repeats_reordering_and_wrap() -> None:
    assert [r["report"] for r in consecutive_reports((_report(UINT32_MAX), _report(0)))] == [
        UINT32_MAX,
        0,
    ]
    for pairs in ((10, 12), (10, 10), (10, 9)):
        with pytest.raises(ValueError, match="nonconsecutive"):
            consecutive_reports(tuple(_report(i) for i in pairs))


@pytest.mark.parametrize(
    "before,after",
    [
        (b"good=12", b"good=012"),
        (b"frames=12", b"frames=4294967296"),
        (b"bits=0:6144", b"bits=0:4294967296"),
        (b"up=1", b"up=2"),
        (b"rxq=0", b"rxq=256"),
        (b"good=12", b"frames=12"),
        (b"good=12", b"good=12 good=12"),
    ],
)
def test_rehashed_malformed_record_rejected(before: bytes, after: bytes) -> None:
    with pytest.raises(ValueError):
        verify_record(_seal((_PREFIX + b"10").replace(before, after)))


def test_maximum_record_and_line_framing() -> None:
    maximum = (
        b"ms=4294967295 frames=4294967295 good=4294967295 "
        b"bits=4294967295:4294967295 errors=4294967295:4294967295 gaps=4294967295 "
        b"reorder=4294967295 crc=4294967295 hdr=4294967295 uart=4294967295 "
        b"overrun=4294967295 up=1 epoch=4294967295 paused=1 txseq=4294967295 "
        b"rxq=255 rxpending=1 resetrefused=4294967295 diagfault=4294967295 report=4294967295"
    )
    raw = _seal(maximum)
    assert len(raw) == 348 and raw.endswith(b" linecrc=261a\n")
    assert verify_record(raw)["bits"] == (1 << 64) - 1
    for invalid in (raw[:-1], raw.replace(b"\n", b"\r\n"), _PREFIX + b"10\n", raw + raw):
        with pytest.raises(ValueError):
            verify_record(invalid)


def test_streaming_capture_exact_bytes_and_cli(tmp_path, capsys) -> None:
    raw = _report(10) + _report(11)
    assert check_capture(BytesIO(raw)) == {"records": 2, "first_report": 10, "last_report": 11}
    for invalid in (b"", _report(10) + _report(12), b"x" * 349, raw[:-1]):
        with pytest.raises(ValueError):
            check_capture(BytesIO(invalid))
    path = tmp_path / "console.log"
    path.write_bytes(raw)
    assert main([str(path)]) == 0
    assert '"physical_validation": false' in capsys.readouterr().out
