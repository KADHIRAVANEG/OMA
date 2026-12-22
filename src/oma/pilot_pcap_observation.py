"""Evaluate byte evidence from one already decoded OMA1 capture record."""

from dataclasses import dataclass
from typing import Literal

from oma.pilot_frame import FRAME_OVERHEAD, MAX_DATAGRAM, FrameObservation, inspect_frame


@dataclass(frozen=True)
class CaptureEvidence:
    frame: FrameObservation | None
    truncated_link_record: bool
    issue: Literal["udp_extent_outside_reported_record", "udp_payload_not_retained"] | None


def inspect_captured_udp(
    stored: bytes,
    *,
    reported_length: int,
    udp_payload_start: int,
    udp_payload_length: int,
    stream_id: int,
) -> CaptureEvidence:
    """Inspect bytes at an externally decoded offset, not a wire or socket receipt.

    Caller must already have established link type, flow, unfragmented datagram
    extent, capture scope and direction. Reported length is from the capture
    record, not necessarily the physical frame length.
    """
    if type(stored) is not bytes:
        raise ValueError("a retained byte record is required")
    if any(type(n) is not int for n in (reported_length, udp_payload_start, udp_payload_length)):
        raise ValueError("lengths and offsets must be integers")
    if reported_length < len(stored) or udp_payload_start < 0:
        raise ValueError("inconsistent reported length or decoded offset")
    if not FRAME_OVERHEAD < udp_payload_length <= MAX_DATAGRAM:
        raise ValueError("outside the declared OMA1 UDP length profile")

    truncated = len(stored) < reported_length
    end = udp_payload_start + udp_payload_length
    if end > reported_length:
        return CaptureEvidence(None, truncated, "udp_extent_outside_reported_record")
    if end > len(stored):
        return CaptureEvidence(None, truncated, "udp_payload_not_retained")
    observation = inspect_frame(stored[udp_payload_start:end], stream_id=stream_id)
    return CaptureEvidence(observation, truncated, None)
