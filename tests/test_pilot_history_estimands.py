"""Independent synthetic history-specific decision and timing controls."""

from fractions import Fraction as F

import pytest

from oma.pilot_drift import US_PER_MINUTE, TimedWindow
from oma.pilot_energy_drift import ExactServiceWindow
from oma.pilot_history import LinkEvent, ObservedSpan
from oma.pilot_history_estimands import ExactEnergyWindow, conditioned_contrasts


def make_block(sequence, power):
    rows, events = [], []
    for slot, (prior, media) in enumerate(zip(sequence, sequence[1:], strict=False)):
        start = slot * 10 * US_PER_MINUTE
        medium = "copper" if media == "C" else "fiber"
        events.append(
            LinkEvent(str(slot), start - 2 * US_PER_MINUTE, start - US_PER_MINUTE, medium)
        )
        rows.append(
            ExactEnergyWindow(
                ExactServiceWindow(
                    TimedWindow(str(slot), medium, start, start + US_PER_MINUTE),
                    60_000_000_000,
                    True,
                ),
                power(prior + media, slot) * 60_000,
            )
        )
    return tuple(rows), tuple(events)


def _trace_blocks(power, *, four=False):
    # Independent witnessed conditioning for each block, no inferred continuity.
    strings = ["CCFFC", "FFCCF"]
    if four:
        strings += ["CFFCC", "FCCFF"]
    result = []
    for sequence in strings:
        rows, events = make_block(sequence, power)
        initial = "copper" if sequence[0] == "C" else "fiber"
        result.append(
            conditioned_contrasts(
                rows,
                events,
                initial=initial,
                span=ObservedSpan(-3 * US_PER_MINUTE, 40 * US_PER_MINUTE),
                settling_min_us=US_PER_MINUTE,
                origin_us=0,
            )
        )
    return result


def test_pooled_ten_percent_pass_is_not_across_history_pass():
    power = {"CC": 10000, "CF": 7000, "FC": 8000, "FF": 8500}
    for result in _trace_blocks(lambda edge, _: power[edge]):
        assert result["equal_history_mixture"].copper_pj_per_bit == 9000
        assert result["equal_history_mixture"].fiber_pj_per_bit == 7750
        assert result["equal_history_mixture"].savings_fraction == F(5, 36)
        assert result["after_copper"].savings_fraction == F(3, 10)
        assert result["after_fiber"].savings_fraction == -F(1, 16)


def test_time_balanced_overall_not_within_history():
    results = _trace_blocks(lambda _, slot: 8000 + 100 * slot)

    def mean(key, attr):
        return sum((getattr(r[key], attr) for r in results), start=F(0)) / len(results)

    assert mean("equal_history_mixture", "delta_power_minutes") == 0
    assert mean("after_copper", "delta_power_minutes") == 10
    assert mean("after_fiber", "delta_power_minutes") == -10
    for key, delta in [("equal_history_mixture", 0), ("after_copper", 100), ("after_fiber", -100)]:
        assert mean(key, "fiber_pj_per_bit") - mean(key, "copper_pj_per_bit") == delta
    rotations = _trace_blocks(lambda _, slot: 8000 + 100 * slot, four=True)
    for key in ("after_copper", "after_fiber"):
        assert sum(r[key].fiber_pj_per_bit - r[key].copper_pj_per_bit for r in rotations) == 0


def test_reject_held_intervening_unknown_or_incomplete():
    rows, events = make_block("CCFFC", lambda _, __: 8000)
    kwargs = dict(
        initial="copper",
        span=ObservedSpan(-4 * US_PER_MINUTE, 40 * US_PER_MINUTE),
        settling_min_us=US_PER_MINUTE,
        origin_us=0,
    )
    with pytest.raises(ValueError):
        conditioned_contrasts(rows[:-1], events[:-1], **kwargs)
    with pytest.raises(ValueError):
        conditioned_contrasts(rows, events[1:], **kwargs)
    earlier = LinkEvent("extra", -3 * US_PER_MINUTE, -2 * US_PER_MINUTE, "fiber")
    with pytest.raises(ValueError):
        conditioned_contrasts(rows, (earlier,) + events, **kwargs)
    with pytest.raises(ValueError):
        conditioned_contrasts(
            rows,
            (LinkEvent("unknown", events[0].start_us, events[0].end_us, None),) + events[1:],
            **kwargs,
        )


def test_rate_weighted_energy_and_moment_are_not_arithmetic_power():
    rows, events = make_block("CCFFC", lambda _, __: 8000)
    changed = ExactEnergyWindow(
        ExactServiceWindow(rows[1].window, 59_400_000_000, True),
        rows[1].integrated_energy_uj,
    )
    data = (rows[0], changed, rows[2], rows[3])
    report = conditioned_contrasts(
        data,
        events,
        initial="copper",
        span=ObservedSpan(-3 * US_PER_MINUTE, 40 * US_PER_MINUTE),
        settling_min_us=US_PER_MINUTE,
        origin_us=0,
    )
    mix = report["equal_history_mixture"]
    assert mix.delta_power_minutes == 0
    assert mix.fiber_pj_per_bit == (F(800000, 99) + 8000) / 2
    assert mix.energy_drift_factors[0] == F(1, 198)
    # Independently compute the time-weighted factor from actual duration/bit count.
    expected = sum(
        F(1000 * (r.window.end_us - r.window.start_us), r.service.delivered_bits)
        * F(r.window.start_us + r.window.end_us, 2 * US_PER_MINUTE)
        * (1 if r.window.medium == "fiber" else -1)
        / 2
        for r in data
    )
    assert mix.energy_drift_factors[1] == expected
