"""Exercise theoretical Ethernet framing; no live traffic or hardware."""

from fractions import Fraction

import pytest

from oma.ethernet_service import (
    OfferedStream,
    UdpFrame,
    complete_frame_limit,
    direction_budget,
    mixed_burst_minimum_us,
    stream_for_useful_rate,
    useful_rate_ceiling,
)


def test_udp_payload_cost_includes_padding_crc_preamble_and_gap():
    assert UdpFrame(0).slot_octets == 84
    assert UdpFrame(18).mac_frame_octets == 64
    assert UdpFrame(19).mac_frame_octets == 65
    assert UdpFrame(64).slot_octets == 130
    assert UdpFrame(1472).mac_frame_octets == 1518
    for value in (True, -1, 1473, 64.5):
        with pytest.raises(ValueError, match="unfragmented"):
            UdpFrame(value)


def test_ipv4_options_and_single_vlan_change_cost_not_the_ip_mtu():
    assert UdpFrame(64, 24, True).slot_octets == 138
    assert UdpFrame(1472, vlan_tag=True).mac_frame_octets == 1522
    assert UdpFrame(0, vlan_tag=True).mac_frame_octets == 64
    for size, header in ((64, 19), (64, 23), (64, 64), (1472, 24)):
        with pytest.raises(ValueError):
            UdpFrame(size, header)


def test_application_sequence_header_occupies_wire_but_not_useful_bits():
    plain = UdpFrame(64)
    labeled = UdpFrame(64, excluded_payload_octets=8)
    assert labeled.slot_octets == plain.slot_octets
    assert (labeled.useful_bits, plain.useful_bits) == (448, 512)
    with pytest.raises(ValueError, match="excluded payload"):
        UdpFrame(64, excluded_payload_octets=65)


def test_gigabit_ceilings_are_exact_and_do_not_use_phy_symbol_rate():
    assert useful_rate_ceiling(UdpFrame(64)) == Fraction(6_400_000_000, 13)
    assert useful_rate_ceiling(UdpFrame(1472)) == Fraction(1_472_000_000_000, 1538)
    assert useful_rate_ceiling(UdpFrame(64), link_bps=100_000_000) == Fraction(640_000_000, 13)
    with pytest.raises(ValueError, match="MAC link rate"):
        useful_rate_ceiling(UdpFrame(64), link_bps=0)


def test_finite_window_does_not_charge_a_trailing_gap():
    frame = UdpFrame(0)
    # 8 Mb/s = exactly one octet-time per microsecond.
    assert complete_frame_limit(frame, elapsed_us=71, link_bps=8_000_000) == 0
    assert complete_frame_limit(frame, elapsed_us=72, link_bps=8_000_000) == 1
    assert complete_frame_limit(frame, elapsed_us=155, link_bps=8_000_000) == 1
    assert complete_frame_limit(frame, elapsed_us=156, link_bps=8_000_000) == 2


def test_offered_rate_keeps_exact_packet_rate_and_distinct_wire_demand():
    target = stream_for_useful_rate(UdpFrame(64), 500_000_000)
    assert target.datagrams_per_second == Fraction(1_953_125, 2)
    assert target.offered_useful_bps == 500_000_000
    assert target.wire_bps == 1_015_625_000
    with pytest.raises(ValueError, match="useful bits"):
        stream_for_useful_rate(UdpFrame(64, excluded_payload_octets=64), 1)
    with pytest.raises(ValueError, match="exact"):
        OfferedStream(UdpFrame(64), 0.5)


def test_same_direction_streams_share_capacity_but_opposite_directions_do_not():
    one = stream_for_useful_rate(UdpFrame(64), 300_000_000)
    assert direction_budget((one,)).status == "within_ideal_budget"
    assert direction_budget((one, one)).status == "exceeds_declared_budget"
    bound = OfferedStream(UdpFrame(0), Fraction(1_000_000_000, 8 * 84))
    assert direction_budget((bound,)).status == "no_headroom"
    assert direction_budget((bound,), reserved_bps=1).status == "exceeds_declared_budget"
    with pytest.raises(ValueError, match="reserved wire"):
        direction_budget((), reserved_bps=-1)


def test_short_burst_can_fail_its_deadline_despite_low_average_rate():
    frame, large = UdpFrame(64), UdpFrame(1472)
    assert mixed_burst_minimum_us(((frame, 1), (large, 1)), link_bps=8_000_000) == 1656
    assert mixed_burst_minimum_us(((frame, 0),)) == 0
    assert mixed_burst_minimum_us(((frame, 2),), link_bps=8_000_000) == 248
    with pytest.raises(ValueError, match="count"):
        mixed_burst_minimum_us(((frame, True),))
