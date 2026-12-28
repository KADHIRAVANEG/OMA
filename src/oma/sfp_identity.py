"""Offline identity evidence for an explicitly selected SFF-8472 module.

These checks are conservative local acceptance rules, not authentication,
physical module identification or a general SFF compliance verdict.
"""

from dataclasses import dataclass

from oma.sfp_rx_diagnostic import RxDiagnostic, decode_rx_diagnostic


@dataclass(frozen=True)
class SfpLabel:
    vendor: str
    part_number: str
    serial_number: str


@dataclass(frozen=True)
class SfpIdentity:
    vendor: str | None
    vendor_oui: bytes | None
    part_number: str | None
    revision: str | None
    serial_number: str | None


def _ascii_field(raw: bytes) -> str | None:
    if not any(raw):
        return None  # Unspecified all-zero field.
    if any(not 0x20 <= v <= 0x7E for v in raw):
        raise ValueError("identity field contains nonprintable ASCII")
    return raw.decode("ascii").rstrip(" ") or None


def decode_sfp_identity(a0: bytes) -> SfpIdentity:
    """Read exactly A0h bytes 0-95 of the selected management format."""
    if type(a0) is not bytes or len(a0) != 96:
        raise ValueError("expected complete A0h base and extended identity bytes 0-95")
    if a0[0] != 0x03:
        raise ValueError("unsupported module management identifier")
    if sum(a0[:63]) & 0xFF != a0[63]:
        raise ValueError("base identifier checksum mismatch")
    if sum(a0[64:95]) & 0xFF != a0[95]:
        raise ValueError("extended identifier checksum mismatch")

    return SfpIdentity(
        _ascii_field(a0[20:36]),
        a0[37:40] if any(a0[37:40]) else None,
        _ascii_field(a0[40:56]),
        _ascii_field(a0[56:60]),
        _ascii_field(a0[68:84]),
    )


def require_label_identity(a0: bytes, expected: SfpLabel) -> SfpIdentity:
    """Require an independently recorded, exact nonempty label tuple.

    This deliberately withholds qualification for missing name, part or
    serial fields, even where a standard permits an unspecified field.
    It never silently treats a different vendor spelling as a match.
    """
    if type(expected) is not SfpLabel:
        raise ValueError("expected independent module label")
    for value, width in (
        (expected.vendor, 16),
        (expected.part_number, 16),
        (expected.serial_number, 16),
    ):
        if (
            type(value) is not str
            or not 1 <= len(value) <= width
            or value != value.strip(" ")
            or any(not 0x20 <= ord(c) <= 0x7E for c in value)
        ):
            raise ValueError("incomplete or malformed expected module label")
    identity = decode_sfp_identity(a0)
    if not identity.vendor or not identity.part_number or not identity.serial_number:
        raise ValueError("identity unresolved: name, part or serial unspecified")
    if (identity.vendor, identity.part_number, identity.serial_number) != (
        expected.vendor,
        expected.part_number,
        expected.serial_number,
    ):
        raise ValueError("identity does not match independently recorded module")
    return identity


def decode_identity_checked_rx(
    before_a0: bytes,
    after_a0: bytes,
    expected: SfpLabel,
    rx_word: bytes,
    status: int,
) -> RxDiagnostic:
    """Decode only after matching two supplied complete identifier snapshots.

    Caller still establishes the actual device/interface and capture interval,
    coherent A2h read, and module association. Matching snapshots do not
    authenticate the device or prove uninterrupted physical attachment.
    """
    require_label_identity(before_a0, expected)
    require_label_identity(after_a0, expected)
    if before_a0 != after_a0:
        raise ValueError("identifier snapshots changed during diagnostic observation")
    return decode_rx_diagnostic(before_a0[64:96], rx_word, status)
