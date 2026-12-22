import pytest

from oma.pilot_frame import PilotFrame
from oma.pilot_pcap_observation import inspect_captured_udp

DATA = PilotFrame(21, 7, bytes(1448)).encode()
START = 42  # Example decoded offset only: recorded Ethernet/IPv4/UDP with no options.
FULL = bytes(START) + DATA


def inspect(stored: bytes, reported: int):
    return inspect_captured_udp(
        stored,
        reported_length=reported,
        udp_payload_start=START,
        udp_payload_length=len(DATA),
        stream_id=21,
    )


@pytest.mark.parametrize("caplen", [62, 96, len(FULL) - 1])
def test_identity_prefix_or_partial_trailer_cannot_verify_full_datagram(caplen: int) -> None:
    result = inspect(FULL[:caplen], len(FULL))
    assert result.frame is None and result.truncated_link_record
    assert result.issue == "udp_payload_not_retained"


def test_trimmed_link_trailer_can_leave_all_decoded_udp_bytes() -> None:
    result = inspect(FULL, len(FULL) + 4)
    assert result.truncated_link_record and result.issue is None
    assert result.frame is not None
    assert result.frame.integrity_ok and result.frame.sequence == 7
    assert result.frame.useful_octets == 1448


def test_complete_record_with_bad_integrity_is_not_a_valid_frame() -> None:
    damaged = FULL[:-1] + bytes([FULL[-1] ^ 1])
    result = inspect(damaged, len(damaged))
    assert result.frame is not None and not result.frame.integrity_ok
    assert not result.truncated_link_record


def test_equal_lengths_do_not_resolve_an_out_of_record_udp_extent() -> None:
    partial = FULL[:96]
    result = inspect(partial, len(partial))
    assert not result.truncated_link_record and result.frame is None
    assert result.issue == "udp_extent_outside_reported_record"


def test_refuse_more_stored_bytes_than_reported() -> None:
    with pytest.raises(ValueError, match="inconsistent"):
        inspect(FULL, len(FULL) - 1)
