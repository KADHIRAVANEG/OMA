"""Use only synthetic fixture bytes to verify the acquisition replay."""

import pytest

from oma.capture_replay import receiver_summary
from oma.paired_link import IntegerBounds


def test_receiver_summary_rejects_ambiguous_duplicate_and_wrong_service_type():
    assert receiver_summary(
        b'{"unique_payload_bits_lo":100,"unique_payload_bits_hi":101,"service_qualified":true}'
    ) == (IntegerBounds(100, 101), True)
    with pytest.raises(ValueError, match="duplicate JSON"):
        receiver_summary(b'{"service_qualified":true,"service_qualified":false}')
    with pytest.raises(ValueError, match="must be boolean"):
        receiver_summary(
            b'{"unique_payload_bits_lo":100,"unique_payload_bits_hi":101,"service_qualified":1}'
        )
