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


@pytest.mark.parametrize(
    "section,key,value",
    [
        ("route", "scope", {"fiber": "OM1"}),
        ("route", "reference_planes", "module diagnostic"),
        ("allowance", "scope", {"fiber": "another fiber"}),
        ("case", "receiver_metric", "modulation_amplitude"),
        ("scope", "power_metric", "average"),
    ],
)
def test_replay_rejects_extra_fields_instead_of_ignoring_evidence(section, key, value):
    import json
    from pathlib import Path

    from oma.optical_channel_io import replay

    case = json.loads(Path("docs/research/fixtures/optical-channel-illustration.json").read_bytes())
    target = (
        case["routes"][0] if section == "route" else case if section == "case" else case[section]
    )
    target[key] = value
    with pytest.raises(ValueError, match="fields must be exactly"):
        replay(json.dumps(case).encode())


@pytest.mark.parametrize("mode", ["duplicate", "empty", "space", "nonstring", "no_routes"])
def test_replay_requires_unambiguous_route_identity(mode):
    import json
    from pathlib import Path

    from oma.optical_channel_io import replay

    case = json.loads(Path("docs/research/fixtures/optical-channel-illustration.json").read_bytes())
    if mode == "no_routes":
        case["routes"] = []
    else:
        case["routes"][0]["id"] = {
            "duplicate": case["routes"][1]["id"],
            "empty": "",
            "space": " route",
            "nonstring": 1,
        }[mode]
    with pytest.raises(ValueError, match="route|Route"):
        replay(json.dumps(case).encode())


def test_replay_rejects_duplicate_loss_even_when_both_values_are_numeric_strings():
    from pathlib import Path

    from oma.optical_channel_io import replay

    raw = Path("docs/research/fixtures/optical-channel-illustration.json").read_bytes()
    # Insert contradictory first occurrence. Last-wins decoding used to ignore it.
    altered = raw.replace(b'"loss_db":', b'"loss_db": ["6", "6"], "loss_db":', 1)
    assert altered != raw
    with pytest.raises(ValueError, match="duplicate field: loss_db"):
        replay(altered)


@pytest.mark.parametrize(
    "cap,state,loss,overall",
    [
        (4, "empty", None, "outside_declared_bounds"),
        (5, "nonempty", Rail(5, 5), "unresolved"),
        (6, "nonempty", Rail(5, 6), "unresolved"),
    ],
)
def test_common_loss_not_independent_marginal_witnesses(cap, state, loss, overall):
    route = replace(ROUTE, loss_db=Rail(3, 6))
    rx = Receiver(Rail(-20, -20), Rail(-5, -5))
    limit = replace(LIMIT, maximum_loss_db=cap)
    result = Direction(Rail(0, 0), rx, route, limit).evaluate()
    assert result.receiver.overall == "unresolved"
    assert result.joint_loss_state == state
    assert result.optimistic_common_loss_db == loss
    assert result.overall == overall


def test_optimistic_launch_and_receiver_corners_do_not_claim_guarantee():
    route = replace(ROUTE, loss_db=Rail(3, 6))
    rx = Receiver(Rail(-20, -19), Rail(-5, -4))
    result = Direction(Rail(-1, 1), rx, route, replace(LIMIT, maximum_loss_db=4)).evaluate()
    # At the optimistic bright corner, 3 dB can pass, but not at all corners.
    assert result.optimistic_common_loss_db == Rail(3, 4)
    assert result.overall == "unresolved"


@pytest.mark.parametrize("missing", ["none", "distance", "scope"])
def test_common_loss_is_not_computed_with_an_inapplicable_allowance(missing):
    route = replace(ROUTE, loss_db=Rail(3, 6))
    rx = Receiver(Rail(-20, -20), Rail(-5, -5))
    limit = replace(LIMIT, maximum_loss_db=4)
    if missing == "none":
        limit = None
    elif missing == "distance":
        route = replace(route, length_m=Rail(999, 999))
    else:
        route = replace(route, scope=replace(SCOPE, fiber="another fiber"))
    result = Direction(Rail(0, 0), rx, route, limit).evaluate()
    assert result.joint_loss_state == "not_applicable"
    assert result.optimistic_common_loss_db is None
    assert result.overall == "unresolved"


def test_weak_limit_can_cut_off_optimistic_loss_range():
    route = replace(ROUTE, loss_db=Rail(3, 9))
    rx = Receiver(Rail(-6, -5), Rail(-4, -3))
    result = Direction(Rail(0, 1), rx, route, replace(LIMIT, maximum_loss_db=9)).evaluate()
    assert result.optimistic_common_loss_db == Rail(3, 7)
    assert result.overall == "unresolved"


def test_empty_receiver_reserve_window_cannot_have_common_loss():
    route = replace(ROUTE, loss_db=Rail(0, 10))
    rx = Receiver(Rail(-8, -7), Rail(-4, -3), weak_reserve_db=3, bright_reserve_db=3)
    result = Direction(Rail(0, 0), rx, route, replace(LIMIT, maximum_loss_db=10)).evaluate()
    assert result.joint_loss_state == "empty"
    assert result.overall == "outside_declared_bounds"


def test_replay_reports_joint_impossibility_even_with_both_marginal_gates_unresolved():
    import json
    from pathlib import Path

    from oma.optical_channel_io import replay

    case = json.loads(Path("docs/research/fixtures/optical-channel-illustration.json").read_bytes())
    case["launch_dbm"] = ["0", "0"]
    case["sensitivity_dbm"] = ["-20", "-20"]
    case["bright_limit_dbm"] = ["-5", "-5"]
    case["allowance"]["maximum_loss_db"] = "4"
    case["routes"] = [case["routes"][0]]
    case["routes"][0]["loss_db"] = ["3", "6"]
    row = replay(json.dumps(case).encode())["routes"][0]
    assert row["receiver_gate"] == row["channel_gate"] == "unresolved"
    assert row["joint_loss_state"] == "empty"
    assert row["optimistic_common_loss_db"] is None
    assert row["overall"] == "outside_declared_bounds"


def test_joint_loss_interval_matches_independent_small_integer_oracle():
    from itertools import combinations_with_replacement, product

    launch_intervals = list(combinations_with_replacement(range(-1, 2), 2))
    threshold_intervals = list(combinations_with_replacement(range(-2, 1), 2))
    loss_intervals = list(combinations_with_replacement(range(3), 2))
    for tx, weak, bright, reserve, loss, cap in product(
        launch_intervals, threshold_intervals, threshold_intervals, (0, 1), loss_intervals, range(3)
    ):
        if weak[1] > bright[0]:
            continue
        rx = Receiver(Rail(*weak), Rail(*bright), reserve, reserve)
        route = replace(ROUTE, loss_db=Rail(*loss))
        result = Direction(Rail(*tx), rx, route, replace(LIMIT, maximum_loss_db=cap)).evaluate()
        possible = {
            attenuation
            for launch, sensitivity, overload, attenuation in product(
                range(tx[0], tx[1] + 1),
                range(weak[0], weak[1] + 1),
                range(bright[0], bright[1] + 1),
                range(loss[0], loss[1] + 1),
            )
            if attenuation <= cap
            and sensitivity + reserve <= launch - attenuation <= overload - reserve
        }
        # All bounds are integral and the possible-loss intersection has integral
        # endpoints, so enumerating this small lattice witnesses any nonempty interval.
        assert result.optimistic_common_loss_db == (
            Rail(min(possible), max(possible)) if possible else None
        )
        assert result.joint_loss_state == ("nonempty" if possible else "empty")
