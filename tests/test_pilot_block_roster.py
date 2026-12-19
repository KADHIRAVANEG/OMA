from fractions import Fraction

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


def test_audit_keeps_service_failures_and_unknowns_outside_measured_mean():
    roster = mod.Roster("bench", tuple(block(k, i, i + 1) for i, k in enumerate("abcde")))
    records = (
        mod.BlockRecord("a", "bench", "met", ("a1", "a2"), Bounds(-5, -3)),
        mod.BlockRecord("b", "bench", "met", ("b1", "b2"), None),
        mod.BlockRecord("c", "bench", "failed", None, None),
        mod.BlockRecord("d", "bench", "unknown", None, None),
    )
    result = mod.audit(roster, records)
    assert result.measured_blocks == ("a",)
    assert result.missing_meter == ("b",)
    assert result.failed_service == ("c",)
    assert result.unknown_service == ("d",)
    assert result.absent_blocks == ("e",)
    assert result.observed_mean_uw == (-5, -3)
    assert result.roster_mean_uw is None
    assert mod.audit(mod.Roster("bench", (roster.blocks[0],)), records[:1]).roster_mean_uw == (
        -5,
        -3,
    )


def test_sensitivity_needs_all_missing_meter_bounds_and_never_imputes_failed_service():
    roster = mod.Roster("bench", (block("a", 1, 2), block("b", 2, 3)))
    a = mod.BlockRecord("a", "bench", "met", ("a1", "a2"), Bounds(-5, -3))
    b = mod.BlockRecord("b", "bench", "met", ("b1", "b2"), None)
    envelope = mod.MissingMeterEnvelope("b", "bench", Bounds(-1, 9), "signed external bound")
    assert mod.sensitivity(roster, (a, b), ()) is None
    assert mod.sensitivity(roster, (a, b), (envelope,)) == (-3, 3)
    assert mod.sensitivity(roster, (a,), ()) is None
    failed = mod.BlockRecord("b", "bench", "failed", None, None)
    with pytest.raises(ValueError, match="service-qualified"):
        mod.sensitivity(roster, (a, failed), (envelope,))
    with pytest.raises(ValueError, match="duplicate"):
        mod.sensitivity(roster, (a, b), (envelope, envelope))


def test_tie_threshold_uses_equal_planned_weights_and_does_not_claim_identification():
    roster = mod.Roster("bench", tuple(block(k, i, i + 1) for i, k in enumerate("abc")))
    a = mod.BlockRecord("a", "bench", "met", ("a1", "a2"), Bounds(-8, -4))
    b = mod.BlockRecord("b", "bench", "met", ("b1", "b2"), Bounds(-5, -1))
    c = mod.BlockRecord("c", "bench", "met", ("c1", "c2"), None)
    assert mod.tie_threshold(roster, (a, b, c)) == (5, 13)
    assert mod.tie_threshold(roster, (a, b)) is None


@pytest.mark.parametrize(
    ("endpoints", "expected"),
    [
        (None, "unavailable"),
        ((-2, -1), "candidate_lower"),
        ((1, 2), "reference_lower"),
        ((-2, 0), "unresolved"),
        ((0, 2), "unresolved"),
        ((0, 0), "unresolved"),
    ],
)
def test_ordering_requires_strict_sign(endpoints, expected):
    interval = tuple(map(Fraction, endpoints)) if endpoints else None
    assert mod.ordering(interval) == expected
