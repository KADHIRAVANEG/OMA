import pytest

from oma.pilot_eee import PortState, Segment, operational_pair, validate_roster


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


def test_metered_topology_cannot_reuse_one_port_in_two_segments():
    a, b = Segment("edge", "A:1", "B:1"), Segment("middle", "B:1", "C:1")
    validate_roster((a,))
    with pytest.raises(ValueError, match="unique"):
        validate_roster((a, b))
