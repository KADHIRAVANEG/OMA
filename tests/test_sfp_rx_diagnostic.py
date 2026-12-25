import pytest

from oma.sfp_rx_diagnostic import RxDiagnostic, decode_rx_diagnostic


def extended(flags: int) -> bytes:
    data = bytearray(32)
    data[1] = 19
    data[28] = flags
    data[31] = sum(data[:31]) & 0xFF
    return bytes(data)


def test_same_word_and_unit_have_different_typed_meanings():
    assert decode_rx_diagnostic(extended(0x68), b"\x03\xe8", 0) == RxDiagnostic(
        "average_power", 1000, 100000
    )
    assert decode_rx_diagnostic(extended(0x60), b"\x03\xe8", 0) == RxDiagnostic(
        "optical_modulation_amplitude", 1000, 100000
    )


@pytest.mark.parametrize(
    ("flags", "reason"),
    [
        (0x50, "external calibration"),
        (0x70, "ambiguous"),
        (0x40, "ambiguous"),
        (0x20, "not declared"),
        (0xE8, "legacy"),
    ],
)
def test_unqualified_type_refuses_numeric_decoding(flags, reason):
    with pytest.raises(ValueError, match=reason):
        decode_rx_diagnostic(extended(flags), b"\x03\xe8", 0)


def test_integrity_and_capture_shape():
    id_bytes = extended(0x68)
    corrupt = bytearray(id_bytes)
    corrupt[28] ^= 0x08
    with pytest.raises(ValueError, match="checksum"):
        decode_rx_diagnostic(bytes(corrupt), b"\x03\xe8", 0)
    for invalid in (b"", id_bytes[:-1], id_bytes + b"\0"):
        with pytest.raises(ValueError, match="A0h"):
            decode_rx_diagnostic(invalid, b"\x03\xe8", 0)
    for invalid in (b"", b"\x00", b"\x00\x00\x00"):
        with pytest.raises(ValueError, match="two-byte"):
            decode_rx_diagnostic(id_bytes, invalid, 0)
    for invalid_status in (-1, 256, True):
        with pytest.raises(ValueError, match="status byte"):
            decode_rx_diagnostic(id_bytes, b"\x03\xe8", invalid_status)
    with pytest.raises(ValueError, match="not ready"):
        decode_rx_diagnostic(id_bytes, b"\x03\xe8", 1)


def test_zero_and_end_of_word_range_are_codes_not_physical_bounds():
    assert decode_rx_diagnostic(extended(0x68), b"\x00\x00", 0).reported_nanowatts == 0
    assert decode_rx_diagnostic(extended(0x68), b"\xff\xff", 0).reported_nanowatts == 6553500
