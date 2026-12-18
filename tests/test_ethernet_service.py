"""Exercise theoretical Ethernet framing; no live traffic or hardware."""

import pytest

from oma.ethernet_service import UdpFrame


def test_udp_payload_cost_includes_padding_crc_preamble_and_gap():
    assert UdpFrame(0).slot_octets == 84
    assert UdpFrame(18).mac_frame_octets == 64
    assert UdpFrame(19).mac_frame_octets == 65
    assert UdpFrame(64).slot_octets == 130
    assert UdpFrame(1472).mac_frame_octets == 1518
    for value in (True, -1, 1473, 64.5):
        with pytest.raises(ValueError, match="unfragmented"):
            UdpFrame(value)
