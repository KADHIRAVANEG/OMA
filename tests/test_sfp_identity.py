"""Synthetic identity and checksum controls, no real module acquisition."""

import pytest

from oma.sfp_identity import (
    SfpIdentity,
    SfpLabel,
    decode_identity_checked_rx,
    decode_sfp_identity,
    require_label_identity,
)
from oma.sfp_rx_diagnostic import RxDiagnostic, decode_rx_diagnostic

EXPECTED = SfpLabel("EXAMPLE OPTICS", "DEMO-SX", "DEMO-A-001")


def seal(data):
    data[63] = sum(data[:63]) % 256
    data[95] = sum(data[64:95]) % 256
    return bytes(data)


def synthetic_page(label=EXPECTED, *, flags=0x68):
    data = bytearray(96)
    data[0] = 3
    data[20:36] = label.vendor.encode("ascii").ljust(16, b" ")
    data[37:40] = b"\x02\x01\x02"
    data[40:56] = label.part_number.encode("ascii").ljust(16, b" ")
    data[56:60] = b"A1  "
    data[68:84] = label.serial_number.encode("ascii").ljust(16, b" ")
    data[92] = flags
    return seal(data)


def test_complete_expected_identifier_and_diagnostic():
    page = synthetic_page()
    assert decode_sfp_identity(page) == SfpIdentity(
        "EXAMPLE OPTICS", b"\x02\x01\x02", "DEMO-SX", "A1", "DEMO-A-001"
    )
    assert require_label_identity(page, EXPECTED) == decode_sfp_identity(page)
    assert decode_identity_checked_rx(page, page, EXPECTED, b"\x03\xe8", 0) == RxDiagnostic(
        "average_power", 1000, 100000
    )


def test_same_valid_numeric_decode_different_serial_withholds_identity():
    a = synthetic_page()
    b = synthetic_page(SfpLabel(EXPECTED.vendor, EXPECTED.part_number, "DEMO-B-002"))
    # Both checksum-valid extended IDs can decode the same reported word;
    # that cannot establish which physical module was observed.
    assert decode_rx_diagnostic(a[64:], b"\x03\xe8", 0) == decode_rx_diagnostic(
        b[64:], b"\x03\xe8", 0
    )
    with pytest.raises(ValueError, match="does not match"):
        decode_identity_checked_rx(b, b, EXPECTED, b"\x03\xe8", 0)
    with pytest.raises(ValueError, match="does not match"):
        decode_identity_checked_rx(a, b, EXPECTED, b"\x03\xe8", 0)


def test_both_identity_labels_match_but_diagnostic_declaration_changed():
    average, oma = synthetic_page(), synthetic_page(flags=0x60)
    assert require_label_identity(average, EXPECTED) == require_label_identity(oma, EXPECTED)
    with pytest.raises(ValueError, match="snapshots changed"):
        decode_identity_checked_rx(average, oma, EXPECTED, b"\x03\xe8", 0)


@pytest.mark.parametrize("index", [20, 63, 68, 95])
def test_both_checksum_domains_are_checked(index):
    data = bytearray(synthetic_page())
    data[index] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        decode_sfp_identity(bytes(data))


@pytest.mark.parametrize("length", [0, 32, 64, 95, 97])
def test_no_base_only_or_partial_identifier(length):
    page = synthetic_page()
    supplied = (page + b"\0")[:length]
    with pytest.raises(ValueError, match="complete"):
        decode_sfp_identity(supplied)


def test_unknown_identifier_with_valid_checksums_is_not_selected_format():
    data = bytearray(synthetic_page())
    data[0] = 0x20
    with pytest.raises(ValueError, match="identifier"):
        decode_sfp_identity(seal(data))


@pytest.mark.parametrize("value", [b"\0" * 16, b" " * 16])
def test_unspecified_serial_is_unresolved_not_a_matching_label(value):
    data = bytearray(synthetic_page())
    data[68:84] = value
    page = seal(data)
    assert decode_sfp_identity(page).serial_number is None
    with pytest.raises(ValueError, match="unresolved"):
        require_label_identity(page, EXPECTED)


def test_oui_only_record_withholds_strict_label_profile():
    data = bytearray(synthetic_page())
    data[20:36] = b" " * 16
    page = seal(data)
    assert decode_sfp_identity(page).vendor_oui == b"\x02\x01\x02"
    with pytest.raises(ValueError, match="unresolved"):
        require_label_identity(page, EXPECTED)


def test_nonprintable_and_incomplete_expected_values_are_refused():
    data = bytearray(synthetic_page())
    data[20] = 0x80
    with pytest.raises(ValueError, match="ASCII"):
        decode_sfp_identity(seal(data))
    with pytest.raises(ValueError, match="expected module label"):
        require_label_identity(
            synthetic_page(), SfpLabel(EXPECTED.vendor, " ", EXPECTED.serial_number)
        )
