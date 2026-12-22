"""Illustrative bounds; no physical meter data."""

import pytest

from oma.meter_operating_screen import MeterOperatingRow


@pytest.mark.parametrize(
    ("current", "pf", "expected"),
    [
        ((40_000, 200_000), (500_000, 1_000_000), "outside_row"),
        ((400_000, 400_000), (1_000_000, 1_000_000), "outside_row"),
        ((400_000, 400_001), (990_000, 990_000), "unresolved"),
        ((400_001, 4_000_000), (990_000, 1_000_000), "passes_current_pf_screen"),
        ((400_001, 4_000_001), (990_000, 1_000_000), "unresolved"),
        ((4_000_001, 4_000_001), None, "outside_row"),
        ((500_000, 550_000), (989_999, 990_000), "unresolved"),
        ((500_000, 550_000), (980_000, 989_999), "outside_row"),
        ((500_000, 550_000), None, "unresolved"),
        (None, (980_000, 989_999), "outside_row"),
        (None, None, "unresolved"),
    ],
)
def test_partial_screen(
    current: tuple[int, int] | None, pf: tuple[int, int] | None, expected: str
) -> None:
    row = MeterOperatingRow(400_000, 4_000_000, 990_000)
    assert row.screen(current_ua=current, pf_ppm=pf) == expected


@pytest.mark.parametrize(
    ("current", "pf"),
    [((2, 1), None), ((-1, 0), None), (None, (0, 1_000_001)), ((True, 2), (0, 1))],
)
def test_malformed_observed_bounds_rejected(
    current: tuple[int, int] | None, pf: tuple[int, int] | None
) -> None:
    with pytest.raises(ValueError):
        MeterOperatingRow(400_000, 4_000_000, 990_000).screen(current_ua=current, pf_ppm=pf)


def test_empty_current_row_rejected() -> None:
    with pytest.raises(ValueError):
        MeterOperatingRow(400_000, 400_000, 990_000)
