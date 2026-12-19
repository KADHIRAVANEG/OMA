import pytest

import oma.pilot_block_roster as mod
from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval


def block(key, start, end):
    return mod.PlannedBlock(key, MeterInterval(start, end))


def test_roster_rejects_duplicate_labels_and_overlapping_clock_spans():
    assert mod.Roster("bench", (block("b", 2, 3), block("a", 1, 2)))
    with pytest.raises(ValueError, match="duplicate"):
        mod.Roster("bench", (block("a", 1, 2), block("a", 2, 3)))
    with pytest.raises(ValueError, match="overlap"):
        mod.Roster("bench", (block("a", 1, 3), block("b", 2, 4)))
    with pytest.raises(ValueError, match="nonempty"):
        mod.Roster("bench", ())


def test_failed_service_is_not_a_power_contrast():
    with pytest.raises(ValueError, match="matched service"):
        mod.BlockRecord("a", "bench", "failed", None, Bounds(-2, -1))
    with pytest.raises(ValueError, match="linked"):
        mod.BlockRecord("a", "bench", "met", None, None)
    with pytest.raises(ValueError, match="distinct"):
        mod.BlockRecord("a", "bench", "met", ("x", "x"), Bounds(-2, -1))


def test_binding_preserves_missing_and_rejects_capture_reuse():
    roster = mod.Roster("bench", (block("a", 1, 2), block("b", 2, 3)))
    second = mod.BlockRecord("b", "bench", "met", ("x", "y"), None)
    assert mod.bind_records(roster, (second,)) == (None, second)
    first = mod.BlockRecord("a", "bench", "failed", ("z", "x"), None)
    with pytest.raises(ValueError, match="reused"):
        mod.bind_records(roster, (second, first))
    with pytest.raises(ValueError, match="multiple"):
        mod.bind_records(roster, (second, second))
    with pytest.raises(ValueError, match="outside"):
        mod.bind_records(roster, (mod.BlockRecord("b", "elsewhere", "unknown", None, None),))
