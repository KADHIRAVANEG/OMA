import pytest

import oma.pilot_block_roster as mod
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
