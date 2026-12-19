import pytest

from oma.pilot_eee import PortState, operational_pair


def test_configured_and_operating_are_independent_observations():
    state = PortState("left/Gi1", "on", "off", True, "status/export-1")
    assert state.state == ("on", "off", True)
    with pytest.raises(ValueError, match="link_up"):
        PortState("left/Gi1", "on", "off", 1, "status/export-1")


@pytest.mark.parametrize(
    ("one", "two", "up", "expected"),
    [
        ("off", "off", True, "off"),
        ("off", "unknown", True, "unknown"),
        ("on", "off", True, "conflicting"),
        ("off", "off", False, "unknown"),
        ("off", "off", None, "unknown"),
        ("on", "on", True, "on"),
        ("off", "not_applicable", True, "conflicting"),
    ],
)
def test_two_live_endpoint_reports(one, two, up, expected):
    a = PortState("A", "on", one, True, "export")
    b = PortState("B", "on", two, up, "export")
    assert operational_pair(a, b) == expected
