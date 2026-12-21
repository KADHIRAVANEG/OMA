from dataclasses import replace

from oma.pilot_baseline import endpoint_id, expected_window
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
