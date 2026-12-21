from dataclasses import replace
from fractions import Fraction

import pytest

from oma.energy_margin import practical_for_pair
from oma.meter_coverage import EnergyBin, MeterInterval
from oma.paired_link import IntegerBounds
from oma.pilot_loaded import Delivered, Direction, Integrated, Plan, evaluate
from oma.pilot_path import Slot
from oma.receiver_evidence import Receipt, ReceiverPlan, SequenceSpan, assess_delivery


def setup_pair() -> tuple[Plan, tuple[Delivered, ...], tuple[Integrated, ...]]:
    # Compact synthetic observation: 100 x 1000 useful bytes over 2 ms per direction.
    copper = Slot("invented-cu", "copper", 0, 2000, "invented-common-clock")
    fiber = Slot("invented-op", "fiber", 3000, 5000, "invented-common-clock")
    plan = Plan(copper, fiber, "one-profile", "both-switches-ac", 390_000_000, 5000, 0, 0)
    receiver = ReceiverPlan(SequenceSpan(0, 100), 1000)
    receipts = tuple(Receipt(i, 1000, True) for i in range(100))
    result = assess_delivery(receiver, (*receipts, receipts[0]), capture_complete=True)
    directions: tuple[Direction, ...] = ("forward", "reverse")
    deliveries = tuple(
        Delivered(slot, direction, plan.profile, result)
        for slot in (copper, fiber)
        for direction in directions
    )
    meters = tuple(
        Integrated(
            slot, plan.boundary, (EnergyBin(MeterInterval(slot.start_us, slot.end_us), energy),)
        )
        for slot, energy in (
            (copper, IntegerBounds(16_000, 16_100)),
            (fiber, IntegerBounds(15_600, 15_700)),
        )
    )
    return plan, deliveries, meters


def test_loaded_pair_counts_duplicate_once_and_reports_exact_ratio():
    plan, deliveries, meters = setup_pair()
    result = evaluate(plan, deliveries, meters)
    assert result.outcome == "optical_lower"
    assert result.copper_pj_per_bit == (Fraction(10_000), Fraction(20_125, 2))
    assert result.optical_pj_per_bit == (Fraction(9_750), Fraction(19_625, 2))


def test_equal_aggregate_but_mismatched_directions_is_not_comparable():
    plan, deliveries, meters = setup_pair()
    lower = replace(deliveries[2].evidence, useful_bits=IntegerBounds(790_000, 790_000))
    higher = replace(deliveries[3].evidence, useful_bits=IntegerBounds(810_000, 810_000))
    result = evaluate(
        plan,
        (
            *deliveries[:2],
            replace(deliveries[2], evidence=lower),
            replace(deliveries[3], evidence=higher),
        ),
        meters,
    )
    assert result.reasons == ("forward_rates_not_matched", "reverse_rates_not_matched")
    assert result.optical_pj_per_bit is None


def test_stale_receiver_and_uncovered_energy_do_not_cancel():
    plan, deliveries, meters = setup_pair()
    stale = replace(plan.fiber, start_us=2999, end_us=4999)
    short = EnergyBin(MeterInterval(0, 1999), IntegerBounds(16_000, 16_100))
    result = evaluate(
        plan,
        (*deliveries[:3], replace(deliveries[3], slot=stale)),
        (replace(meters[0], bins=(short,)), meters[1]),
    )
    assert result.reasons == ("copper_meter_uncovered", "fiber_reverse_receiver_join_mismatch")
    assert result.copper_pj_per_bit is None and result.optical_pj_per_bit is None


def test_missing_and_different_boundary_are_separate_reasons():
    plan, deliveries, meters = setup_pair()
    result = evaluate(
        plan, deliveries[1:], (meters[0], replace(meters[1], boundary="fiber-module-rail"))
    )
    assert result.reasons == ("copper_forward_receiver_missing", "fiber_meter_join_mismatch")


def test_incomplete_export_is_not_zero_loss_even_when_all_ids_seen():
    plan, deliveries, meters = setup_pair()
    unknown = replace(deliveries[0].evidence, capture_complete=False)
    result = evaluate(plan, (replace(deliveries[0], evidence=unknown), *deliveries[1:]), meters)
    assert result.reasons == ("copper_forward_receiver_incomplete",)


@pytest.mark.parametrize("role", ["delivery", "meter"])
def test_duplicate_roles_are_invalid_not_first_wins(role):
    plan, deliveries, meters = setup_pair()
    if role == "delivery":
        deliveries += (deliveries[0],)
    else:
        meters += (meters[0],)
    with pytest.raises(ValueError, match="ambiguous evidence"):
        evaluate(plan, deliveries, meters)


def test_overlapping_or_separate_epoch_plans_refused():
    plan, _, _ = setup_pair()
    with pytest.raises(ValueError, match="overlap"):
        replace(plan, fiber=replace(plan.fiber, start_us=1999))
    with pytest.raises(ValueError, match="common clock"):
        replace(plan, fiber=replace(plan.fiber, epoch="rebooted-clock"))


def test_strict_order_does_not_resolve_a_predeclared_three_percent_saving():
    plan, deliveries, meters = setup_pair()
    decision = evaluate(plan, deliveries, meters)
    assert decision.outcome == "optical_lower"
    practical = practical_for_pair(
        decision, candidate="optical", minimum_ppm=30_000, minimum_pj_per_bit=100
    )
    assert practical is not None
    assert (practical.relative, practical.absolute, practical.together) == (
        "unresolved",
        "established",
        "unresolved",
    )


def test_touching_loaded_intervals_remain_unresolved():
    plan, deliveries, meters = setup_pair()
    wide = replace(meters[1].bins[0], energy_uj=IntegerBounds(15_600, 16_000))
    decision = evaluate(plan, deliveries, (meters[0], replace(meters[1], bins=(wide,))))
    assert decision.outcome == "unresolved"
    assert decision.reasons == ()
    assert decision.copper_pj_per_bit is not None
    assert decision.optical_pj_per_bit is not None
    assert decision.copper_pj_per_bit[0] == decision.optical_pj_per_bit[1]
