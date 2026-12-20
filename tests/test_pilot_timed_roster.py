from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.pilot_block_roster import BlockRecord, MissingMeterEnvelope, PlannedBlock, Roster
from oma.pilot_leg_window import TwoSlots, Window, Witness
from oma.pilot_meter_leg import Boundary, Leg, Lineage, MissingMeterLeg, SurvivingMeterLeg
from oma.pilot_timed_roster import compare, conditional_power, join_timing, qualify_lineage


def setup_case():
    def make(i: int):
        start = i * 100
        name = f"b{i}"
        planned = PlannedBlock(name, MeterInterval(start, start + 100))
        slots = TwoSlots(
            planned,
            "lab",
            "run-clock",
            MeterInterval(start + 5, start + 40),
            MeterInterval(start + 50, start + 95),
            10,
        )
        rec = BlockRecord(name, "lab", "met", (f"ref{i}", f"cand{i}"), Bounds(-70, -50))
        a = Witness(
            f"ref{i}",
            "run-clock",
            Window(Bounds(start + 8, start + 9), Bounds(start + 20, start + 21)),
        )
        b = Witness(
            f"cand{i}",
            "run-clock",
            Window(Bounds(start + 54, start + 55), Bounds(start + 70, start + 71)),
        )
        return planned, slots, rec, a, b

    first, second = make(0), make(1)
    return (
        Roster("lab", (first[0], second[0])),
        (first[1], second[1]),
        (first[2], second[2]),
        (*first[3:], *second[3:]),
    )


def test_join_retains_service_failure_and_absence_independently() -> None:
    roster, plans, outcomes, stamps = setup_case()
    failed = replace(outcomes[0], service="failed", delta_uw=None)
    first, second = join_timing(roster, plans, (failed,), stamps[:2])
    assert first.timing.overall == "qualified"
    assert first.record.service == "failed" and not first.eligible
    assert second.record is second.timing is None and not second.eligible
    row = join_timing(roster, plans, outcomes, stamps[:2])[1]
    assert row.record.service == "met" and row.timing.overall == "unresolved"
    assert not row.eligible


def test_unresolved_window_cannot_contribute_to_subset_or_roster_mean() -> None:
    roster, plans, outcomes, stamps = setup_case()
    contrast = replace(outcomes[1], delta_uw=Bounds(130, 220))
    report = compare(roster, plans, (outcomes[0], contrast), stamps[:2])
    assert report.measured_blocks == ("b0",)
    assert report.observed_mean_uw == (-70, -50)
    assert report.roster_mean_uw is None
    timed = compare(roster, plans, (outcomes[0], contrast), stamps)
    assert timed.roster_mean_uw == (30, 85)


def test_missing_meter_bound_never_stands_in_for_missing_time_evidence() -> None:
    roster, plans, outcomes, stamps = setup_case()
    outcomes = outcomes[0], replace(outcomes[1], delta_uw=None)
    fallback = MissingMeterEnvelope("b1", "lab", Bounds(130, 220), "synthetic bound")
    result = conditional_power(roster, plans, outcomes, stamps, (fallback,))
    assert result.bound_uw == (30, 85)
    assert result.tie_uw == (50, 70)
    without = conditional_power(roster, plans, outcomes, stamps[:2], ())
    assert without.bound_uw is without.tie_uw is None
    with pytest.raises(ValueError, match="missing meter"):
        conditional_power(roster, plans, outcomes, stamps[:2], (fallback,))


def fixture_lineage(duration=12):
    boundary = Boundary("two-switch-ac", duration)
    return Lineage(
        SurvivingMeterLeg(
            Leg("b1", "lab", "reference", "ref1"), boundary, "retained", Bounds(800, 820)
        ),
        MissingMeterLeg(
            Leg("b1", "lab", "candidate", "cand1"),
            boundary,
            "independent",
            "declared not measured",
            Bounds(950, 1020),
        ),
    )


def test_bound_operands_cannot_bypass_service_capture_timing() -> None:
    roster, plans, outcomes, stamps = setup_case()
    outcomes = outcomes[0], replace(outcomes[1], delta_uw=None)
    entry = fixture_lineage()
    stamps = (*stamps[:3], replace(stamps[3], span=Window(Bounds(154, 155), Bounds(166, 167))))
    rows = join_timing(roster, plans, outcomes, stamps)
    assert qualify_lineage(rows, (entry,)) == ((entry, outcomes[1]),)
    rows = join_timing(roster, plans, outcomes, stamps[:2])
    with pytest.raises(ValueError, match="timing-qualified"):
        qualify_lineage(rows, (entry,))


def test_declared_meter_duration_must_be_possible_for_both_arms() -> None:
    roster, plans, outcomes, stamps = setup_case()
    outcomes = outcomes[0], replace(outcomes[1], delta_uw=None)
    rows = join_timing(roster, plans, outcomes, stamps)
    # Reference duration 11–13 us; candidate duration 15–17 us.
    with pytest.raises(ValueError, match="duration contradicts"):
        qualify_lineage(rows, (fixture_lineage(12),))
    with pytest.raises(ValueError, match="duration contradicts"):
        qualify_lineage(rows, (fixture_lineage(16),))


def test_join_requires_one_roster_clock_even_if_local_checks_would_pass() -> None:
    roster, plans, outcomes, stamps = setup_case()
    plans = plans[0], replace(plans[1], clock_epoch="other-clock")
    stamps = (*stamps[:2], *(replace(w, clock_epoch="other-clock") for w in stamps[2:]))
    with pytest.raises(ValueError, match="common clock epoch"):
        compare(roster, plans, outcomes, stamps)
