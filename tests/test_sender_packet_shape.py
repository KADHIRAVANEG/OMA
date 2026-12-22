"""Software-only controls for the offered datagram mix."""

from dataclasses import replace

import pytest

from oma.ethernet_service import UdpFrame, direction_budget, stream_for_useful_rate
from oma.pilot_frame import FRAME_OVERHEAD
from oma.sender_burst import Capture, Departure, compare_packet_shape


def capture(label: str, sizes: tuple[int, ...]) -> Capture:
    events = tuple(Departure(str(i), i, i, size) for i, size in enumerate(sizes))
    return Capture(label, "synthetic", "ab", "fixed", 0, 2000, True, events)


def test_equal_useful_rate_can_double_offered_packets() -> None:
    left, right = capture("left", (1000,) * 100), capture("right", (500,) * 200)
    assert left.total_bytes == right.total_bytes == 100_000
    result = compare_packet_shape(left, right)
    assert result.status == "different_size_counts"
    assert result.left == ((1000, 100),)
    assert result.right == ((500, 200),)
    for size, expected in [(1000, 436_000_000), (500, 472_000_000)]:
        frame = UdpFrame(size + FRAME_OVERHEAD, excluded_payload_octets=FRAME_OVERHEAD)
        offered = stream_for_useful_rate(frame, 400_000_000)
        assert direction_budget((offered,)).offered_wire_bps == expected


def test_equal_datagram_and_byte_totals_can_still_hide_size_difference() -> None:
    left, right = capture("left", (500, 1000)), capture("right", (750, 750))
    assert len(left.events) == len(right.events) and left.total_bytes == right.total_bytes
    assert compare_packet_shape(left, right).status == "different_size_counts"


def test_same_histogram_does_not_require_same_order() -> None:
    left, right = capture("left", (500, 1000)), capture("right", (1000, 500))
    assert compare_packet_shape(left, right).status == "same_size_counts"


LEFT = capture("left", (500,))
RIGHT = capture("right", (500,))


@pytest.mark.parametrize(
    "right,reason",
    [
        (replace(RIGHT, direction="ba"), "direction_boundary_or_profile_mismatch"),
        (replace(RIGHT, stop_us=1999), "unequal_capture_duration"),
        (replace(RIGHT, complete=None), "right:incomplete_or_unknown_capture"),
        (replace(RIGHT, events=()), "right:no_offered_datagrams"),
        (replace(RIGHT, events=RIGHT.events * 2), "right:duplicate_event_key"),
        (LEFT, "capture_reused"),
    ],
)
def test_ineligible_capture_keeps_histograms_unavailable(right: Capture, reason: str) -> None:
    result = compare_packet_shape(LEFT, right)
    assert result.status == "unqualified"
    assert result.left is result.right is None
    assert reason in result.reasons
