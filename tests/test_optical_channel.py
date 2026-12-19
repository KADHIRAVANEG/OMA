from dataclasses import replace
from fractions import Fraction as F

import pytest

from oma.optical_channel import (
    Allowance,
    ChannelScope,
    Direction,
    Route,
    assess_duplex,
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


def test_power_pass_cannot_hide_excess_channel_loss():
    result = Direction(LAUNCH, RX, ROUTE, LIMIT).evaluate()
    assert result.receiver.received_dbm == Rail(F(-31, 2), -9)
    assert result.receiver.overall == "within_declared_bounds"
    assert result.channel.margin_db == Rail(-1, -1)
    assert result.overall == "outside_declared_bounds"


def test_channel_pass_cannot_hide_overload():
    result = Direction(Rail(3, 3), RX, replace(ROUTE, loss_db=Rail(2, 2)), LIMIT).evaluate()
    assert result.channel.state == "within_declared_bounds"
    assert result.receiver.received_dbm == Rail(1, 1)
    assert result.overall == "outside_declared_bounds"


def test_passing_strand_cannot_average_away_failing_strand():
    ab = Direction(LAUNCH, RX, replace(ROUTE, loss_db=Rail(4, 4)), LIMIT)
    ba = Direction(LAUNCH, RX, ROUTE, LIMIT)
    pair = assess_duplex(ab, ba)
    assert pair.ab.overall == "within_declared_bounds"
    assert pair.ba.overall == pair.overall == "outside_declared_bounds"


def test_vendor_context_case_is_reproducible_and_not_a_measurement():
    from hashlib import sha256
    from pathlib import Path

    from oma.optical_channel_io import replay

    raw = Path("docs/research/fixtures/optical-channel-illustration.json").read_bytes()
    result = replay(raw)
    assert result["input_sha256"] == sha256(raw).hexdigest()
    rows = result["routes"]
    assert isinstance(rows, list)
    assert [x["overall"] for x in rows] == [
        "within_declared_bounds",
        "outside_declared_bounds",
        "unresolved",
    ]
    assert all(x["receiver_gate"] == "within_declared_bounds" for x in rows)
    assert rows[1]["channel_margin_db"] == ["-1", "-1"]
    assert rows[2]["channel_margin_db"] is None
    with pytest.raises(ValueError, match="illustrative"):
        replay(raw.replace(b"illustrative_specification_screen", b"measured"))
