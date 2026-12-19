import pytest

from oma.pilot_eee import PortState


def test_configured_and_operating_are_independent_observations():
    state = PortState("left/Gi1", "on", "off", True, "status/export-1")
    assert state.state == ("on", "off", True)
    with pytest.raises(ValueError, match="link_up"):
        PortState("left/Gi1", "on", "off", 1, "status/export-1")
