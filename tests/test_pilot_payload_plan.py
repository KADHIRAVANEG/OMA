import io
from pathlib import Path

import pytest

from oma.meter_coverage import MeterInterval
from oma.pilot_deadline import TimeBounds
from oma.pilot_frame import PilotFrame, local_duplex_payload
from oma.pilot_receipt_bundle import RawObservation, ReceiptScope, replay_bundle, write_bundle
from oma.receiver_evidence import ReceiverPlan, SequenceSpan
from oma.receiver_window_bitmap import bitmap_delivery_bounds
from oma.receiver_window_io import iter_receipts


def test_known_payload_recipe() -> None:
    # Independently generated with printf (no newline) and OpenSSL SHAKE-256.
    assert local_duplex_payload(18, 4095, 8) == bytes.fromhex("4846dc2e69f27545")


def test_payload_plan_changes_only_the_intended_delivery_verdict(tmp_path: Path) -> None:
    scope = ReceiptScope("control", "reverse", "sim", 18, 4)
    payload = local_duplex_payload(18, 0, 8)
    correct = PilotFrame(18, 0, payload).encode()
    target = local_duplex_payload(18, 1, 8)
    wrong = PilotFrame(18, 1, bytes([target[0] ^ 1]) + target[1:]).encode()
    run = tmp_path / "control"
    observations = [
        RawObservation(TimeBounds(10, 10), correct, "one_datagram"),
        RawObservation(TimeBounds(11, 11), wrong, "one_datagram"),
        RawObservation(TimeBounds(12, 12), correct, "one_datagram"),
    ]
    write_bundle(run, scope, observations)

    def bounds(strict: bool, complete: bool) -> tuple[int, int]:
        bundle = replay_bundle(run, local_duplex_payload_octets=8 if strict else None)
        result = bitmap_delivery_bounds(
            ReceiverPlan(SequenceSpan(0, 2), 8),
            MeterInterval(0, 20),
            iter_receipts(
                io.StringIO(bundle.csv), capture="control", direction="reverse", epoch="sim"
            ),
            capture_complete=complete,
            bitmap_budget_bytes=8,
        )
        return result.useful_bits.lo, result.useful_bits.hi

    assert bounds(False, True) == (128, 128)
    assert bounds(True, True) == (64, 64)
    assert bounds(True, False) == (64, 128)


@pytest.mark.parametrize("size", [0, 1449, True])
def test_invalid_plan_rejected_even_for_empty_bundle(tmp_path: Path, size: int) -> None:
    run = tmp_path / "empty"
    write_bundle(run, ReceiptScope("control", "reverse", "sim", 18, 4), [])
    with pytest.raises(ValueError, match="planned payload length"):
        replay_bundle(run, local_duplex_payload_octets=size)
