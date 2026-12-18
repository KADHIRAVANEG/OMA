"""Synthetic acquisition provenance, not physical measurements."""

from dataclasses import replace

import pytest

from oma.capture_identity import BoundCapture, CaptureIdentity, CaptureWindow
from oma.meter_coverage import MeterInterval


def identity():
    return CaptureIdentity("test-session", "run-1", "copper", "meter", "pair-ac", "host", "boot-1")


@pytest.mark.parametrize(
    "field,value", [("session", ""), ("epoch", " epoch"), ("medium", "x"), ("role", "x")]
)
def test_identity_needs_experiment_medium_role_and_timebase(field, value):
    with pytest.raises(ValueError, match="capture"):
        replace(identity(), **{field: value})


def test_capture_window_requires_a_known_origin_mapping():
    local = MeterInterval(0, 600_000_000)
    mapped = CaptureWindow(identity(), local, 32).mapped
    assert mapped == MeterInterval(32, 600_000_032)
    with pytest.raises(ValueError, match="offset"):
        CaptureWindow(identity(), local, True)


def test_raw_bytes_and_sidecar_must_both_match_the_expected_capture():
    expected = CaptureWindow(identity(), MeterInterval(0, 600), 0)
    capture = BoundCapture.from_bytes(expected, b"copper capture")
    capture.check(expected, b"copper capture")
    with pytest.raises(ValueError, match="raw bytes"):
        capture.check(expected, b"fiber capture")
    wrong = replace(expected, identity=replace(expected.identity, run="wrong"))
    with pytest.raises(ValueError, match="planned role"):
        BoundCapture.from_bytes(wrong, b"same bytes").check(expected, b"same bytes")
