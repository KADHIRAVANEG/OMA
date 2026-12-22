"""Reproduce the optional pilot mirror-egress screen, not capture behavior."""

from fractions import Fraction

from oma.ethernet_service import GIGABIT, UdpFrame, direction_budget, stream_for_useful_rate
from oma.pilot_frame import FRAME_OVERHEAD, MAX_USEFUL_OCTETS

FRAME = UdpFrame(MAX_USEFUL_OCTETS + FRAME_OVERHEAD, excluded_payload_octets=FRAME_OVERHEAD)


def test_full_duplex_workload_fits_sources_but_not_shared_analyzer_egress() -> None:
    stream = stream_for_useful_rate(FRAME, 800_000_000)
    assert (FRAME.useful_bits, FRAME.slot_octets) == (8 * 1448, 1538)
    one_way = direction_budget((stream,))
    both_copies = direction_budget((stream, stream))
    assert one_way.offered_wire_bps == Fraction(800_000_000 * 1538, 1448)
    assert one_way.status == "within_ideal_budget"
    assert both_copies.offered_wire_bps == Fraction(1_600_000_000 * 1538, 1448)
    assert both_copies.status == "exceeds_declared_budget"


def test_asymmetric_traffic_still_shares_one_destination_budget() -> None:
    outgoing = stream_for_useful_rate(FRAME, 800_000_000)
    incoming = stream_for_useful_rate(FRAME, 100_000_000)
    without_reserve = direction_budget((outgoing, incoming))
    with_reserve = direction_budget((outgoing, incoming), reserved_bps=50_000_000)
    assert without_reserve.status == "within_ideal_budget"
    assert with_reserve.status == "exceeds_declared_budget"
    assert without_reserve.offered_wire_bps == with_reserve.offered_wire_bps


def test_exact_destination_capacity_has_no_headroom() -> None:
    # Use a synthetic capacity of 500,000 total frame slots/sec
    # at 250,000 frame copies from each direction.
    stream = stream_for_useful_rate(FRAME, 250_000 * FRAME.useful_bits)
    link_bps = 500_000 * 8 * 1538
    assert direction_budget((stream, stream), link_bps=link_bps).status == "no_headroom"
    assert direction_budget((stream, stream), link_bps=GIGABIT).slack_bps < 0
