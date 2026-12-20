from dataclasses import replace

import pytest

from oma.pilot_path import Design, End, Fixed, Link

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
