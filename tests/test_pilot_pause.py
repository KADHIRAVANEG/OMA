from fractions import Fraction

import pytest

import oma.pilot_pause as mod
from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval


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


def test_rollback_is_rejected_even_across_a_missing_read():
    with pytest.raises(ValueError, match="decreased"):
        mod.monotone_prefixes((sample(0, 0, 8), sample(1, 1, None), sample(2, 2, 0)))
    assert mod.monotone_prefixes((sample(1, 1, None), sample(2, 2, 9))) == ((Bounds(2, 2), 9),)


def test_window_uses_inner_lower_and_enclosing_upper_without_time_proration():
    assumed = mod.Witness(stream(), True, "reset-free exact prefix evidence")
    accepted = MeterInterval(10, 20)
    rows = (sample(5, 5, 7), sample(10, 11, 9), sample(18, 20, 11), sample(21, 24, 12))
    assert mod.count_window(accepted, assumed, rows) == mod.CountEvidence(2, 5)
    assert mod.count_window(accepted, assumed, rows[1:3]) == mod.CountEvidence(2, None)
    assert mod.count_window(accepted, assumed, rows[::3]) == mod.CountEvidence(0, 5)
    assert mod.count_window(accepted, mod.Witness(stream(), False, ""), rows) == mod.CountEvidence(
        None, None
    )


def test_positive_outer_delta_does_not_locate_an_increment_inside():
    assert mod.observation(mod.CountEvidence(0, 1)) == "unresolved"
    assert mod.observation(mod.CountEvidence(0, 0)) == "zero_increments"
    assert mod.observation(mod.CountEvidence(1, None)) == "observed_in_window"
    assert mod.observation(mod.CountEvidence(None, None)) == "unresolved"


def test_peer_counters_are_not_added_or_required_to_equal():
    tx = stream()
    rx = mod.Stream("test", "right/1", "left/1", "rx", "peer-counter-epoch")
    result = mod.peer_reports(tx, mod.CountEvidence(1, 1), rx, mod.CountEvidence(0, 1))
    assert result.transmit == mod.CountEvidence(1, 1)
    assert result.receive == mod.CountEvidence(0, 1)
    with pytest.raises(ValueError, match="directed hop"):
        mod.peer_reports(tx, result.transmit, stream("rx"), result.receive)


def test_nominal_timer_depends_on_operand_not_count_or_average_service():
    large = mod.nominal_timer_s(65535, 1_000_000_000)
    assert mod.nominal_timer_s(0, 1_000_000_000) == 0
    assert large == Fraction(3355392, 100_000_000)
    assert 800_000_000 < Fraction(800_000_000) / (1 - large) < 828_000_000
    with pytest.raises(ValueError, match="16-bit"):
        mod.nominal_timer_s(65536, 1_000_000_000)
