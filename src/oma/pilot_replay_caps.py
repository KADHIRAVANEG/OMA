"""Check lower bounds against the optional shakedown's software caps, not disk."""

import argparse
import json
from dataclasses import asdict, dataclass

from oma.pilot_frame import FRAME_OVERHEAD, MAX_USEFUL_OCTETS
from oma.pilot_receipt_bundle import RAW_BUNDLE_MAX_BYTES
from oma.sender_offer_io import SENDER_ATTEMPT_LIMIT

_DENOMINATOR_US = 1_000_000


@dataclass(frozen=True)
class ReplayCapScreen:
    minimum_unique_datagrams: int
    minimum_raw_hex_bytes: int
    sender_attempt_limit: int
    raw_bundle_byte_limit: int
    sender_limit_exceeded: bool
    raw_limit_exceeded: bool


def replay_capacity(useful_bps: int, duration_us: int, useful_octets: int) -> ReplayCapScreen:
    """Assume one raw receipt per useful packet in one ordered direction."""
    if (
        any(type(x) is not int or x <= 0 for x in (useful_bps, duration_us, useful_octets))
        or useful_octets > MAX_USEFUL_OCTETS
    ):
        raise ValueError("positive integer rate, duration and framed useful size required")
    per_packet = useful_octets * 8 * _DENOMINATOR_US
    target = useful_bps * duration_us
    packets = (target + per_packet - 1) // per_packet
    raw_hex = 2 * (useful_octets + FRAME_OVERHEAD) * packets
    return ReplayCapScreen(
        packets,
        raw_hex,
        SENDER_ATTEMPT_LIMIT,
        RAW_BUNDLE_MAX_BYTES,
        packets > SENDER_ATTEMPT_LIMIT,
        raw_hex >= RAW_BUNDLE_MAX_BYTES,  # The CSV header alone needs additional bytes.
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("useful-bps", "duration-us", "useful-octets"):
        parser.add_argument(f"--{name}", type=int, required=True)
    args = parser.parse_args()
    try:
        screen = replay_capacity(args.useful_bps, args.duration_us, args.useful_octets)
    except ValueError as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "classification": "software_caps_only",
                "screen": asdict(screen),
                "full_window_capture_qualified": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
