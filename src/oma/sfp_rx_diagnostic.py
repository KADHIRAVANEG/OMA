"""Offline receive-power word decoding for internally calibrated SFF-8472 data."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RxDiagnostic:
    metric: Literal["average_power", "optical_modulation_amplitude"]
    word: int
    reported_nanowatts: int


def decode_rx_diagnostic(extended_id: bytes, rx_word: bytes, status: int) -> RxDiagnostic:
    """Decode supplied raw bytes only, not a calibrated channel-loss result.

    extended_id is A0h bytes 64-95 (inclusive), rx_word A2h bytes 104-105
    obtained by one coherent read, and status A2h byte 110. The caller
    must establish same module, revision, read coherency and provenance.
    Externally calibrated and unsupported legacy formats are not decoded.
    """
    if type(extended_id) is not bytes or len(extended_id) != 32:
        raise ValueError("expected A0h bytes 64-95")
    if sum(extended_id[:31]) & 0xFF != extended_id[31]:
        raise ValueError("extended identifier checksum mismatch")
    if type(rx_word) is not bytes or len(rx_word) != 2:
        raise ValueError("expected coherent two-byte RX power word")
    if type(status) is not int or not 0 <= status <= 255:
        raise ValueError("expected one status byte")
    flags = extended_id[92 - 64]
    if flags & 0x80:
        raise ValueError("unsupported legacy diagnostic type")
    if not flags & 0x40:
        raise ValueError("diagnostic monitoring not declared")
    calibration = flags & 0x30
    if calibration == 0x10:
        raise ValueError("external calibration requires separate coefficients")
    if calibration != 0x20:
        raise ValueError("ambiguous diagnostic calibration declaration")
    if status & 1:
        raise ValueError("diagnostic data not ready")
    word = int.from_bytes(rx_word, "big")
    metric: Literal["average_power", "optical_modulation_amplitude"] = (
        "average_power" if flags & 0x08 else "optical_modulation_amplitude"
    )
    return RxDiagnostic(metric, word, 100 * word)
