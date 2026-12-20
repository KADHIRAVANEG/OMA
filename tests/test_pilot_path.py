from dataclasses import replace

import pytest

from oma.pilot_path import Design, End, Fixed, Link, Slot, Witness, audit, differences, span_state

COPPER = Link("copper", End("A", "u1", "cage", "CuA"), End("B", "u1", "cage", "CuB"), "cable1")
FIBER = Link("fiber", End("A", "u1", "cage", "OptA"), End("B", "u1", "cage", "OptB"), "fiber1")


def test_port_and_module_explicit() -> None:
    with pytest.raises(ValueError, match="requires"):
        replace(COPPER.left, module=None)
    with pytest.raises(ValueError, match="cannot claim"):
        replace(COPPER.left, kind="native")
    with pytest.raises(ValueError, match="one identity"):
        replace(COPPER, right=replace(COPPER.right, module="CuA"))


FIXED = Fixed("both switches", "host A copper unchanged", "host B copper unchanged", "1G-test")
DESIGN = Design(COPPER, FIBER, FIXED, "same_cages")


def test_native_rj45_is_not_a_same_cage_comparison() -> None:
    native = replace(
        COPPER, left=End("A", "T1", "native", None), right=End("B", "T1", "native", None)
    )
    with pytest.raises(ValueError, match="same-cage"):
        replace(DESIGN, copper=native)
    assert Design(native, FIBER, FIXED, "configured_systems").pairing == "configured_systems"
    with pytest.raises(ValueError, match="ordered switch"):
        replace(DESIGN, fiber=replace(FIBER, left=FIBER.right, right=FIBER.left))


C = Slot("C", "copper", 10, 20, "one clock")
F = Slot("F", "fiber", 30, 40, "one clock")
WC = Witness("e1", C, COPPER, FIXED)
WF = Witness("e2", F, FIBER, FIXED)


def test_declared_window_and_witness_ids() -> None:
    with pytest.raises(ValueError, match="interval"):
        replace(C, end_us=10)
    with pytest.raises(ValueError, match="witness"):
        replace(WC, witness="")


def test_same_model_label_would_not_mask_replaced_physical_module() -> None:
    swapped = replace(FIBER, left=replace(FIBER.left, module="second OptA serial"))
    w = replace(WF, link=swapped, fixed=replace(FIXED, access_b="replugged alternate port"))
    assert differences(FIBER, FIXED, w) == ("a_module_changed", "access_b_changed")


def test_do_not_extrapolate_ports_from_edge_or_wrong_epoch() -> None:
    assert span_state(C, replace(C, start_us=9, end_us=21)) == "covers"
    assert span_state(C, replace(C, start_us=11)) == "partial"
    assert span_state(C, replace(C, start_us=20, end_us=21)) == "foreign"
    assert span_state(C, replace(C, epoch="after reboot")) == "foreign"


def test_roster_preserves_missing_and_internal_change() -> None:
    assert [r.state for r in audit(DESIGN, (C, F), (WC, WF))] == ["compatible", "compatible"]
    assert audit(DESIGN, (C, F), (WC,))[1].state == "unresolved"
    partial = replace(WF, slot=replace(F, start_us=31))
    assert audit(DESIGN, (C, F), (WC, partial))[1].state == "unresolved"
    bad = replace(
        partial,
        witness="mid-run switch",
        link=replace(FIBER, right=replace(FIBER.right, module="interloper")),
    )
    assert audit(DESIGN, (C, F), (WC, WF, bad))[1].issues == ("b_module_changed",)
    with pytest.raises(ValueError, match="foreign"):
        audit(DESIGN, (C, F), (replace(WC, slot=replace(C, epoch="bad")), WF))
    with pytest.raises(ValueError, match="unique"):
        audit(DESIGN, (C, F), (WC, WC))
