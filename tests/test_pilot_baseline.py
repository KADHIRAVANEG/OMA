from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.pilot_baseline import (
    IdleInput,
    Meter,
    endpoint_id,
    evaluate,
    examine_idle,
    expected_window,
    meter_state,
    pair_baselines,
)
from oma.pilot_idle import LinkRecord, Workload
from oma.pilot_path import Design, End, Fixed, Link, Outcome, Slot, Witness

C = Link("copper", End("A", "u1", "cage", "Cu1"), End("B", "u1", "cage", "Cu2"), "copper-installed")
F = Link("fiber", End("A", "u1", "cage", "Opt1"), End("B", "u1", "cage", "Opt2"), "fiber-installed")
FIXED = Fixed("fixed meter", "access1", "access2", "idle policy")
DESIGN = Design(C, F, FIXED, "same_cages")
SC = Slot("c0", "copper", 10, 20, "e1")
SF = Slot("f0", "fiber", 30, 40, "e1")


def test_expected_endpoint_order_is_derived_without_alias_collision() -> None:
    wc = expected_window(DESIGN, SC)
    wf = expected_window(DESIGN, SF)
    assert wc.endpoints == wf.endpoints == ("1:A:u1", "1:B:u1")
    assert wc.profile != wf.profile
    assert endpoint_id(End("A:B", "C", "native", None)) != endpoint_id(
        End("A", "B:C", "native", None)
    )
    assert endpoint_id(replace(C.left, module="other")) == endpoint_id(C.left)


def test_equal_durations_and_ids_do_not_license_window_or_port_swaps() -> None:
    w = expected_window(DESIGN, SC)
    i = IdleInput(w, (), None)
    assert examine_idle(DESIGN, SC, None) == ("missing", None)
    assert examine_idle(DESIGN, SC, i)[0] == "unresolved"
    for altered in (
        replace(w, start_us=11, end_us=21),
        replace(w, endpoints=("1:B:u1", "1:A:u1")),
        replace(w, profile="another copper assembly"),
    ):
        assert examine_idle(DESIGN, SC, replace(i, window=altered)) == (
            "capture_join_mismatch",
            None,
        )


MC = Meter("m1", FIXED.meter, SC, Bounds(8000000, 8020000))
MF = Meter("m2", FIXED.meter, SF, Bounds(7920000, 7950000))


def test_meter_boundary_is_not_inferred_from_id_or_nominal_power() -> None:
    assert meter_state(DESIGN, SC, MC) == "bound"
    assert meter_state(DESIGN, SC, None) == "missing"
    assert (
        meter_state(DESIGN, SC, replace(MC, boundary="one switch only")) == "capture_join_mismatch"
    )
    assert (
        meter_state(DESIGN, SC, replace(MC, slot=replace(SC, start_us=9)))
        == "capture_join_mismatch"
    )


def idle(s: Slot) -> IdleInput:
    w = expected_window(DESIGN, s)
    rows = tuple(
        LinkRecord(
            f"{s.capture}-link-{i}",
            w.capture,
            e,
            w.epoch,
            w.profile,
            "linked",
            Bounds(w.start_us, w.start_us),
            Bounds(w.end_us, w.end_us),
        )
        for i, e in enumerate(w.endpoints)
    )
    return IdleInput(
        w,
        rows,
        Workload(f"{s.capture}-traffic", s.capture, s.epoch, s.start_us, s.end_us, 0, 0, 0, 0),
    )


WC = Witness("p1", SC, C, FIXED)
WF = Witness("p2", SF, F, FIXED)


def test_local_gate_is_a_conjunction_not_a_vote() -> None:
    path = Outcome(SC.capture, "compatible", ())
    assert evaluate(DESIGN, SC, path, idle(SC), MC).admitted_power_uw == MC.mean_uw
    bad = replace(path, state="mismatch", issues=("a_module_changed",))
    result = evaluate(DESIGN, SC, bad, idle(SC), MC)
    assert result.admitted_power_uw is None
    assert result.path_issues == ("a_module_changed",)
    assert result.idle_state == "qualified_linked_idle"
    assert evaluate(DESIGN, SC, path, None, MC).admitted_power_uw is None
    assert evaluate(DESIGN, SC, path, idle(SC), None).admitted_power_uw is None


def test_pair_uses_both_bound_inputs_and_keeps_sign() -> None:
    good = pair_baselines(DESIGN, (SC, SF), (WC, WF), (idle(SC), idle(SF)), (MC, MF))
    assert good.fiber_minus_copper_uw == Bounds(-100000, -50000)
    pending = pair_baselines(DESIGN, (SC, SF), (WC, WF), (idle(SC),), (MC, MF))
    assert pending.fiber_minus_copper_uw is None
    assert pending.legs[0].admitted_power_uw == MC.mean_uw


def test_no_relabeling_or_shared_witness_across_independent_legs() -> None:
    a, b = idle(SC), idle(SF)
    reversed_time = (replace(SF, start_us=0, end_us=10), SC)
    fslot = reversed_time[0]
    result = pair_baselines(
        DESIGN,
        reversed_time,
        (WC, replace(WF, slot=fslot)),
        (idle(fslot), a),
        (replace(MF, slot=fslot), MC),
    )
    assert result.fiber_minus_copper_uw == Bounds(-100000, -50000)
    bad = replace(MF, witness=MC.witness)
    with pytest.raises(ValueError, match="reused"):
        pair_baselines(DESIGN, (SC, SF), (WC, WF), (a, b), (MC, bad))
    with pytest.raises(ValueError, match="unique frozen"):
        pair_baselines(
            DESIGN,
            (SC, SF),
            (WC, WF),
            (a, replace(b, window=replace(b.window, capture="stale"))),
            (MC, MF),
        )
