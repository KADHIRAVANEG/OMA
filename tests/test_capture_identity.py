"""Synthetic acquisition provenance, not physical measurements."""

from dataclasses import replace

import pytest

from oma.capture_identity import CaptureIdentity, CaptureWindow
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
