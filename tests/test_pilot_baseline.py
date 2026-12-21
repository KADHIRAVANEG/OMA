from dataclasses import replace

from oma.pilot_baseline import IdleInput, endpoint_id, examine_idle, expected_window
from oma.pilot_path import Design, End, Fixed, Link, Slot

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
