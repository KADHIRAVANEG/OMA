import pytest

import oma.pilot_pause as mod
from oma.meter_aperture import Bounds


def stream(direction="tx"):
    return mod.Stream("test", "left/1", "right/1", direction, "scope-1")


def sample(a, b, count, *, source=None):
    return mod.Snapshot(source or stream(), Bounds(a, b), count)


def test_unavailable_snapshot_is_not_explicit_zero():
    assert sample(0, 0, None).count is None
    assert sample(0, 0, 0).count == 0
    with pytest.raises(ValueError, match="nonnegative integer"):
        sample(0, 0, False)
    with pytest.raises(ValueError, match="physical hop"):
        mod.Stream("test", "same", "same", "rx", "scope-1")


def test_witness_requires_scope_and_a_real_order():
    with pytest.raises(ValueError, match="continuity"):
        mod.Witness(stream(), True, "")
    with pytest.raises(ValueError, match="direction"):
        mod.validate(stream(), (sample(0, 0, 0, source=stream("rx")),))
    with pytest.raises(ValueError, match="order"):
        mod.validate(stream(), (sample(0, 3, 0), sample(2, 5, 0)))
