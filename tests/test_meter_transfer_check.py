"""Invented bounded reference profile, not instrument verification records."""

from dataclasses import replace

import pytest

from oma.meter_aperture import Bounds
from oma.meter_coverage import MeterInterval
from oma.meter_transfer_check import ReferencePower, check_transfer

SEC = 1_000_000
JOULE = 10**12
WINDOW = MeterInterval(0, 600 * SEC)
PROFILE = (
    ReferencePower(MeterInterval(0, 200 * SEC), Bounds(3_990_000, 4_010_000)),
    ReferencePower(MeterInterval(200 * SEC, 600 * SEC), Bounds(9_990_000, 10_010_000)),
)


@pytest.mark.parametrize(
    "reading,budget,expected",
    [(4800, 6, "within_budget"), (4200, 6, "outside_budget"), (4805, 6, "unresolved")],
)
def test_integral_checks_reference_duration_weights(
    reading: int, budget: int, expected: str
) -> None:
    result = check_transfer(
        WINDOW,
        PROFILE,
        WINDOW,
        Bounds(reading * JOULE, reading * JOULE),
        independently_aligned=True,
        budget_pj=budget * JOULE,
    )
    assert result.reference_pj == Bounds(4794 * JOULE, 4806 * JOULE)
    assert result.discrepancy_pj == Bounds((reading - 4806) * JOULE, (reading - 4794) * JOULE)
    assert result.status == expected


@pytest.mark.parametrize(
    "profile,window,witness",
    [
        (PROFILE[:1], WINDOW, True),
        (PROFILE, MeterInterval(1, 600 * SEC), True),
        (PROFILE, WINDOW, None),
    ],
)
def test_incomplete_or_unbound_inputs_are_not_zero_error(
    profile: tuple[ReferencePower, ...], window: MeterInterval, witness: bool | None
) -> None:
    assert (
        check_transfer(
            WINDOW, profile, window, Bounds(0, 0), independently_aligned=witness, budget_pj=0
        ).discrepancy_pj
        is None
    )


def test_overlap_is_not_a_second_dose_of_reference_energy() -> None:
    overlap = replace(PROFILE[1], support=MeterInterval(200 * SEC - 1, WINDOW.end_us))
    with pytest.raises(ValueError, match="overlap"):
        check_transfer(
            WINDOW,
            (PROFILE[0], overlap),
            WINDOW,
            Bounds(0, 0),
            independently_aligned=True,
            budget_pj=0,
        )


def test_aggregate_transfer_can_hide_opposite_operating_point_errors() -> None:
    """A valid net-energy check does not qualify the individual operating points."""
    first = MeterInterval(0, 100 * SEC)
    second = MeterInterval(100 * SEC, 200 * SEC)
    whole = MeterInterval(0, 200 * SEC)
    profile = (
        ReferencePower(first, Bounds(6_700_000, 6_700_000)),
        ReferencePower(second, Bounds(7_300_000, 7_300_000)),
    )
    aggregate = check_transfer(
        whole,
        profile,
        whole,
        Bounds(1400 * JOULE, 1400 * JOULE),
        independently_aligned=True,
        budget_pj=5 * JOULE,
    )
    assert aggregate.status == "within_budget"
    assert aggregate.reference_pj == Bounds(1400 * JOULE, 1400 * JOULE)
    assert aggregate.discrepancy_pj == Bounds(0, 0)

    # Separate independently reference-bounded export for each span.
    for segment, reading, error in zip(profile, (681, 719), (11, -11), strict=True):
        result = check_transfer(
            segment.support,
            (segment,),
            segment.support,
            Bounds(reading * JOULE, reading * JOULE),
            independently_aligned=True,
            budget_pj=5 * JOULE,
        )
        assert result.status == "outside_budget"
        assert result.discrepancy_pj == Bounds(error * JOULE, error * JOULE)
