from dataclasses import replace

import pytest

from oma.pilot_path import End, Link

COPPER = Link("copper", End("A", "u1", "cage", "CuA"), End("B", "u1", "cage", "CuB"), "cable1")
FIBER = Link("fiber", End("A", "u1", "cage", "OptA"), End("B", "u1", "cage", "OptB"), "fiber1")


def test_port_and_module_explicit() -> None:
    with pytest.raises(ValueError, match="requires"):
        replace(COPPER.left, module=None)
    with pytest.raises(ValueError, match="cannot claim"):
        replace(COPPER.left, kind="native")
    with pytest.raises(ValueError, match="one identity"):
        replace(COPPER, right=replace(COPPER.right, module="CuA"))
