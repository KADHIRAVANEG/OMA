from dataclasses import replace
from fractions import Fraction as F

import pytest

from oma.optical_channel import (
    Allowance,
    ChannelScope,
    Route,
    check_channel,
)
from oma.optical_window import Rail, Receiver

SCOPE = ChannelScope("documented optic family", "1 Gb/s", "OM3", "optics ports", "rated profile")
LIMIT = Allowance(SCOPE, Rail(1000, 1000), 5, "spec row")
ROUTE = Route(SCOPE, Rail(1000, 1000), Rail(6, 6), "invented loss")
LAUNCH = Rail(F(-19, 2), -3)
RX = Receiver(Rail(-17, -17), Rail(0, 0))


@pytest.mark.parametrize(
    ("loss", "state", "margin"),
    [
        (Rail(4, 5), "within_declared_bounds", Rail(0, 1)),
        (Rail(5, 6), "unresolved", Rail(-1, 0)),
        (Rail(6, 7), "outside_declared_bounds", Rail(-2, -1)),
    ],
)
def test_exact_allowance_edges(loss, state, margin):
    result = check_channel(replace(ROUTE, loss_db=loss), LIMIT)
    assert result.state == state
    assert result.margin_db == margin


@pytest.mark.parametrize("length", [Rail(5, 5), Rail(999, 1001), Rail(1001, 1001)])
def test_no_extrapolation_from_a_maximum_distance_row(length):
    result = check_channel(replace(ROUTE, length_m=length), LIMIT)
    assert result.reason == "distance_not_covered"
    assert result.margin_db is None


@pytest.mark.parametrize(
    ("field", "new"),
    [
        ("fiber", "OM2"),
        ("reference_planes", "monitor"),
        ("operating_profile", "unknown"),
        ("service", "different"),
        ("optics", "another family"),
    ],
)
def test_each_scope_key_matters(field, new):
    scope = replace(SCOPE, **{field: new})
    assert check_channel(replace(ROUTE, scope=scope), LIMIT).reason == "configuration_mismatch"


def test_missing_row_is_unresolved_not_pass():
    assert check_channel(ROUTE, None).reason == "no_allowance"
