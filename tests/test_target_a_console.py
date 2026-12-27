from binascii import crc_hqx
from io import BytesIO

import pytest

from oma.target_a_console import (
    UINT32_MAX,
    check_capture,
    check_measurement_window,
    consecutive_reports,
    main,
    verify_record,
)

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


def _window_report(number: int, **values: int) -> bytes:
    fields = dict(
        ms=1000,
        frames=12,
        good=12,
        bits=6144,
        errors=0,
        gaps=0,
        reorder=0,
        crc=0,
        hdr=0,
        uart=0,
        overrun=0,
        up=1,
        epoch=2,
        paused=1,
        txseq=12,
        rxq=0,
        rxpending=0,
        resetrefused=0,
        diagfault=0,
    )
    fields.update(values)
    tokens = [
        f"{name}={value >> 32}:{value & UINT32_MAX}"
        if name in ("bits", "errors")
        else f"{name}={value}"
        for name, value in fields.items()
    ]
    return _seal((" ".join(tokens) + f" report={number}").encode("ascii"))


def test_measurement_window_counter_deltas_do_not_claim_service() -> None:
    first = _window_report(10)
    # Five candidates: two newly qualified, one reordered, one bad CRC,
    # and one payload mismatch with a matching CRC.
    second = _window_report(
        11, ms=2020, frames=17, good=14, bits=8704, errors=2, reorder=1, crc=1, txseq=20
    )
    result = check_measurement_window(BytesIO(first + second), 1500)
    assert result["delta_frames"] == 5
    assert result["delta_bits"] == 2560
    assert result["delta_errors"] == 2
    assert result["delta_good"] == 2
    assert result["delta_txseq"] == 8
    assert result["elapsed_local_ms"] == 1020


@pytest.mark.parametrize(
    "changes,message",
    [
        ({"ms": 1999}, "local report gap"),
        ({"ms": 2501}, "local report gap"),
        ({"epoch": 3}, "epoch changed"),
        ({"good": 11}, "decreased"),
        ({"bits": 6145}, "compared payload increment"),
        ({"frames": 13, "bits": 6656, "errors": 513}, "mismatch increment"),
        ({"frames": 13, "bits": 6656, "good": 13, "crc": 1}, "disjoint frame outcome"),
        ({"txseq": 0}, "decreased"),
    ],
)
def test_rehashed_semantic_contradictions_are_rejected(changes, message) -> None:
    second = _window_report(11, **({"ms": 2000} | changes))
    raw = _window_report(10) + second
    # Each record is CRC-sealed and ordinal-consecutive; the old byte-only
    # check accepts it. The stronger optional review must abstain.
    assert check_capture(BytesIO(raw))["records"] == 2
    with pytest.raises(ValueError, match=message):
        check_measurement_window(BytesIO(raw), 1500)


@pytest.mark.parametrize(
    "changes",
    [
        {"frames": 13, "bits": 6656, "good": 13, "errors": 1},
        {"frames": 13, "bits": 6656, "reorder": 1, "errors": 1},
        {"frames": 13, "bits": 6656, "errors": 0},
        {"frames": 14, "bits": 7168, "good": 13, "crc": 1, "errors": 513},
        {"frames": 15, "bits": 7680, "crc": 1, "errors": 1},
    ],
)
def test_mismatch_count_must_agree_with_qualified_frame_outcomes(changes) -> None:
    raw = _window_report(10) + _window_report(11, ms=2000, **changes)
    assert check_capture(BytesIO(raw))["records"] == 2
    with pytest.raises(ValueError, match="payload mismatch increment contradicts frame outcomes"):
        check_measurement_window(BytesIO(raw), 1500)


@pytest.mark.parametrize(
    "changes,expected",
    [
        ({"frames": 13, "bits": 6656, "crc": 1}, 0),
        ({"frames": 13, "bits": 6656, "crc": 1, "errors": 512}, 512),
        ({"frames": 13, "bits": 6656, "errors": 1}, 1),
        ({"frames": 13, "bits": 6656, "errors": 512}, 512),
        ({"frames": 14, "bits": 7168, "good": 13, "reorder": 1}, 0),
        ({"frames": 15, "bits": 7680, "crc": 1, "errors": 2}, 2),
        ({"frames": 15, "bits": 7680, "crc": 1, "errors": 1536}, 1536),
    ],
)
def test_mismatch_bounds_allow_crc_only_failures_and_inclusive_edges(changes, expected) -> None:
    raw = _window_report(10) + _window_report(11, ms=2000, **changes)
    assert check_measurement_window(BytesIO(raw), 1500)["delta_errors"] == expected


@pytest.mark.parametrize(
    "changes",
    [
        {"gaps": 1},
        {"frames": 13, "bits": 6656, "reorder": 1, "gaps": 1},
        {"frames": 13, "bits": 6656, "crc": 1, "gaps": 1},
        {"frames": 13, "bits": 6656, "good": 13, "gaps": 1 << 31},
    ],
)
def test_impossible_sequence_gap_increment_is_rejected(changes) -> None:
    raw = _window_report(10) + _window_report(11, ms=2000, **changes)
    assert check_capture(BytesIO(raw))["records"] == 2
    with pytest.raises(ValueError, match="sequence gap increment contradicts"):
        check_measurement_window(BytesIO(raw), 1500)


@pytest.mark.parametrize("gap", [0, (1 << 31) - 1])
def test_qualified_forward_sequence_gap_inclusive_edge(gap: int) -> None:
    raw = _window_report(10) + _window_report(11, ms=2000, frames=13, bits=6656, good=13, gaps=gap)
    assert check_measurement_window(BytesIO(raw), 1500)["delta_gaps"] == gap


@pytest.mark.parametrize("offset", [1, 512])
def test_measurement_window_rejects_constant_impossible_counter_offset(offset: int) -> None:
    # Both records have correct CRCs, consecutive ordinals and consistent
    # increments, but neither absolute counter pair can come from the firmware.
    first = _window_report(10, bits=6144 + offset)
    second = _window_report(11, ms=2000, frames=13, good=13, bits=6656 + offset)
    raw = first + second
    assert check_capture(BytesIO(raw))["records"] == 2
    with pytest.raises(ValueError, match="absolute compared payload count"):
        check_measurement_window(BytesIO(raw), 1500)


def test_measurement_window_accepts_consistent_prior_frame_wrap() -> None:
    prior_bits = (1 << 32) * 512
    first = _window_report(10, bits=prior_bits + 6144)
    second = _window_report(11, ms=2000, frames=13, good=13, bits=prior_bits + 6656)
    result = check_measurement_window(BytesIO(first + second), 1500)
    assert result["delta_frames"] == 1
    assert result["delta_bits"] == 512
    # Synthetic arithmetic control only: no previous wrap or session
    # history is inferred from a consistent snapshot.


def test_measurement_window_rejects_wrapping_and_unbounded_inputs() -> None:
    first, second = _window_report(UINT32_MAX), _window_report(0, ms=2000)
    assert check_capture(BytesIO(first + second))["records"] == 2
    with pytest.raises(ValueError, match="wrapping report attempts"):
        check_measurement_window(BytesIO(first + second), 1500)
    with pytest.raises(ValueError, match="at least two"):
        check_measurement_window(BytesIO(first), 1500)
    for bad in (999, True, 1 << 31):
        with pytest.raises(ValueError, match="maximum report gap"):
            check_measurement_window(BytesIO(first + second), bad)


def test_optional_measurement_window_cli(tmp_path, capsys) -> None:
    path = tmp_path / "bounded.log"
    path.write_bytes(_window_report(10) + _window_report(11, ms=2000))
    assert main([str(path), "--max-report-gap-ms", "1500"]) == 0
    result = capsys.readouterr().out
    assert '"elapsed_local_ms": 1000' in result
    assert '"physical_validation": false' in result
