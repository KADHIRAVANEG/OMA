from fractions import Fraction as Q

import pytest

from oma.optical_window import PassivePath, Rail, received_dbm


def test_passive_path_and_received_power_keep_the_correct_corners():
    path = PassivePath(Rail(1, 2), Rail(2, 3))
    loss = path.loss_at(Q(1, 2), pad_db=Rail(Q(1, 10), Q(1, 5)))
    assert loss == Rail(Q(21, 10), Q(37, 10))
    assert received_dbm(Rail(-5, -2), loss) == Rail(Q(-87, 10), Q(-41, 10))


def test_nonphysical_loss_values_and_floats_are_rejected():
    with pytest.raises(ValueError, match="nonnegative"):
        PassivePath(Rail(-1, 2), Rail(2, 3))
    with pytest.raises(ValueError, match="nonnegative"):
        received_dbm(Rail(0, 1), Rail(-1, 0))
    with pytest.raises(ValueError, match="exact"):
        Rail(-1.0, 0)


def test_a_strong_sensitivity_margin_cannot_waive_receiver_overload():
    from oma.optical_window import Receiver, check_received

    rx = Receiver(Rail(-8, -7), Rail(-4, -3))
    assert check_received(Rail(-2, -1), rx).weak_gate == "within_declared_bounds"
    assert check_received(Rail(-2, -1), rx).bright_gate == "outside_declared_bounds"
    assert check_received(Rail(-6, -3), rx).overall == "unresolved"
    result = check_received(Rail(-7, -4), rx)
    assert result.weak_margin_db.lo == result.bright_margin_db.lo == 0
    assert result.overall == "within_declared_bounds"


def test_guard_bands_can_eliminate_even_the_optimistic_receiver_window():
    from oma.optical_window import Receiver, check_received

    rx = Receiver(Rail(-8, -7), Rail(-4, -3), weak_reserve_db=3, bright_reserve_db=3)
    result = check_received(Rail(-10, 0), rx)
    assert result.weak_gate == result.bright_gate == "unresolved"
    assert result.overall == "outside_declared_bounds"


def test_overload_sets_a_positive_minimum_while_sensitivity_sets_a_maximum():
    from oma.optical_window import GuaranteedReach, Receiver, guaranteed_reach

    rx = Receiver(Rail(-8, -7), Rail(-4, -3))
    reach = guaranteed_reach(Rail(-3, -1), PassivePath(Rail(0, 1), Rail(3, 4)), rx)
    assert reach is None  # A 1 m minimum and 0.75 m maximum cannot both hold.
    reach = guaranteed_reach(Rail(-2, -1), PassivePath(Rail(0, 0), Rail(4, 4)), rx)
    assert reach == GuaranteedReach(Q(3, 4), Q(5, 4))


def test_zero_loss_slope_never_creates_reach_from_an_infeasible_launch():
    from oma.optical_window import GuaranteedReach, Receiver, guaranteed_reach

    rx = Receiver(Rail(-12, -10), Rail(-4, -3))
    path = PassivePath(Rail(0, 0), Rail(0, 0))
    assert guaranteed_reach(Rail(-8, -5), path, rx) == GuaranteedReach(Q(0), None)
    assert guaranteed_reach(Rail(-8, -2), path, rx) is None
    assert guaranteed_reach(Rail(-11, -5), path, rx) is None


def test_toleranced_extra_loss_can_fix_a_bright_end_but_spend_weak_margin():
    from oma.optical_window import Receiver, guaranteed_nominal_pad

    rx = Receiver(Rail(-8, -7), Rail(-4, -3))
    path = PassivePath(Rail(0, 0), Rail(4, 4))
    data = Rail(-2, -1), path, rx
    result = guaranteed_nominal_pad(*data, distance_m=0, symmetric_tolerance_db=Q(1, 4))
    assert result == Rail(Q(13, 4), Q(19, 4))
    assert guaranteed_nominal_pad(*data, distance_m=0, symmetric_tolerance_db=2) is None
    assert guaranteed_nominal_pad(*data, distance_m=Q(5, 4), symmetric_tolerance_db=0) == (
        Rail(0, 0)
    )


def test_named_pad_candidates_distinguish_bright_unresolved_good_and_weak():
    from oma.optical_window import PadOption, Receiver, compare_pad_options

    launch = Rail(-2, -1)
    path = PassivePath(Rail(0, 0), Rail(4, 4))
    rx = Receiver(Rail(-8, -7), Rail(-4, -3))
    pads = (
        PadOption("bypass", 0, 0),
        PadOption("marginal", 3, Q(1, 4)),
        PadOption("within", 4, Q(1, 4)),
        PadOption("excess", 8, Q(1, 4)),
    )
    states = compare_pad_options(launch, path, rx, distance_m=0, candidates=pads)
    assert [x.check.overall for x in states] == [
        "outside_declared_bounds",
        "unresolved",
        "within_declared_bounds",
        "outside_declared_bounds",
    ]
    assert states[0].check.bright_gate == "outside_declared_bounds"
    assert states[3].check.weak_gate == "outside_declared_bounds"


def test_numeric_dbm_labels_do_not_make_distinct_metrics_or_planes_interchangeable():
    from dataclasses import replace

    from oma.optical_window import OpticalScope, ScopedSource, incompatible_scopes

    scope = OpticalScope("average_power", "band-x", "lane-rate-ber", "env", "tx-face", "rx-face")
    launch = ScopedSource(scope, "launch-reference")
    path = ScopedSource(replace(scope, receive_plane="before-coupler"), "path-reference")
    receiver = ScopedSource(
        replace(scope, metric="modulation_amplitude", service_profile="other-ber"),
        "receiver-reference",
    )
    assert incompatible_scopes(launch, path, receiver) == (
        "path_receive_plane_mismatch",
        "receiver_metric_mismatch",
        "receiver_service_profile_mismatch",
    )
    assert incompatible_scopes(launch, ScopedSource(scope, "another-source"), launch) == ()
