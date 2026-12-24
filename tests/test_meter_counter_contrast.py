"""Exact shared-endpoint counter correlation controls."""

from fractions import Fraction as F
from itertools import product

import pytest

from oma.meter_counter import CounterReading
from oma.meter_counter_contrast import CounterWindow, Endpoint, correlated_mean_power_difference_w
from oma.paired_link import IntegerBounds
from oma.pilot_drift import TimedWindow


def endpoints(n, *, duration=600_000_000, error=18_000_000):
    return tuple(
        Endpoint(
            str(i),
            CounterReading(
                i * duration,
                "ac",
                "epoch",
                IntegerBounds(
                    i * duration * 8 + 100_000_000 - error, i * duration * 8 + 100_000_000 + error
                ),
            ),
        )
        for i in range(n)
    )


def block(points, order):
    return tuple(
        CounterWindow(
            TimedWindow(
                str(i), medium, points[i].reading.timestamp_us, points[i + 1].reading.timestamp_us
            ),
            points[i],
            points[i + 1],
            "both switches",
            True,
        )
        for i, medium in enumerate(order)
    )


def test_adjacent_same_medium_cancels_but_opposite_doubles():
    points = endpoints(9)
    order = ("copper", "fiber", "fiber", "copper", "fiber", "copper", "copper", "fiber")
    windows = block(points, order)
    assert correlated_mean_power_difference_w(windows) == (-F(".09"), F(".09"))
    # Independent rectangular corners of nine actual cumulative variables,
    # recomputing each window and averaging by medium. Strict increase holds
    # at every corner of this synthetic fixture.
    outcomes = []
    for values in product(*[(p.reading.total_uj.lo, p.reading.total_uj.hi) for p in points]):
        powers = [F(b - a, 600_000_000) for a, b in zip(values, values[1:], strict=False)]
        c = sum((p for p, m in zip(powers, order, strict=True) if m == "copper"), F(0)) / 4
        f = sum((p for p, m in zip(powers, order, strict=True) if m == "fiber"), F(0)) / 4
        outcomes.append(f - c)
    assert (min(outcomes), max(outcomes)) == (-F(".09"), F(".09"))
    # Naively allocating four independent endpoint errors per pair across
    # four averaged pairs gives 0.12 W; shared reading IDs reduce that only
    # where the signed coefficient cancels.
    assert F(4 * 18_000_000, 600_000_000) == F(".12")


def test_opposite_medium_shared_endpoint_not_cancelled():
    windows = block(endpoints(3), ("copper", "fiber"))
    assert correlated_mean_power_difference_w(windows) == (-F(".12"), F(".12"))


def test_separate_windows_do_not_get_fictitious_endpoint_sharing():
    points = endpoints(4)
    order = ("copper", "fiber")
    windows = tuple(
        CounterWindow(
            TimedWindow(
                str(i),
                medium,
                points[2 * i].reading.timestamp_us,
                points[2 * i + 1].reading.timestamp_us,
            ),
            points[2 * i],
            points[2 * i + 1],
            "both switches",
            True,
        )
        for i, medium in enumerate(order)
    )
    assert correlated_mean_power_difference_w(windows) == (-F(".12"), F(".12"))


def test_conflicting_shared_identity_rejected():
    rows = block(endpoints(3), ("copper", "fiber"))
    r = rows[1]
    wrong = Endpoint("new-id", r.before.reading)
    with pytest.raises(ValueError, match="Ambiguous"):
        correlated_mean_power_difference_w(
            (rows[0], CounterWindow(r.window, wrong, r.after, r.scope, True))
        )
    wrong = Endpoint(
        r.before.record_id,
        CounterReading(
            r.before.reading.timestamp_us,
            "ac",
            "epoch",
            IntegerBounds(4_000_000_000, 5_000_000_000),
        ),
    )
    with pytest.raises(ValueError, match="Conflicting"):
        correlated_mean_power_difference_w(
            (rows[0], CounterWindow(r.window, wrong, r.after, r.scope, True))
        )


def test_global_counter_reversal_rejected_even_when_each_window_rises():
    p = tuple(
        Endpoint(str(i), CounterReading(i * 100, "ac", "epoch", IntegerBounds(v, v)))
        for i, v in enumerate([0, 1000, 800, 900])
    )
    rows = (
        CounterWindow(TimedWindow("c", "copper", 0, 100), p[0], p[1], "both", True),
        CounterWindow(TimedWindow("f", "fiber", 200, 300), p[2], p[3], "both", True),
    )
    with pytest.raises(ValueError, match="nondecreasing"):
        correlated_mean_power_difference_w(rows)
