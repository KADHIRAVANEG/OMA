"""Screen two necessary conditions for using a quoted AC power accuracy row."""

from dataclasses import dataclass
from typing import Literal

RowStatus = Literal["outside_row", "unresolved", "passes_current_pf_screen"]


def _bounds(pair: tuple[int, int], limit: int | None = None) -> None:
    low, high = pair
    if (
        type(low) is not int
        or type(high) is not int
        or not 0 <= low <= high
        or (limit is not None and high > limit)
    ):
        raise ValueError("expected ordered nonnegative integer bounds within the domain")


@dataclass(frozen=True)
class MeterOperatingRow:
    """An open current floor, closed current ceiling and closed minimum true PF."""

    current_floor_ua: int
    current_ceiling_ua: int
    minimum_pf_ppm: int

    def __post_init__(self) -> None:
        _bounds((self.current_floor_ua, self.current_ceiling_ua))
        _bounds((0, self.minimum_pf_ppm), 1_000_000)
        if self.current_floor_ua == self.current_ceiling_ua:
            raise ValueError("current floor must be lower than ceiling")

    def screen(
        self,
        *,
        current_ua: tuple[int, int] | None,
        pf_ppm: tuple[int, int] | None,
    ) -> RowStatus:
        """Check bounds, not a nominal reading, and never qualify measurement accuracy."""
        if current_ua is not None:
            _bounds(current_ua)
        if pf_ppm is not None:
            _bounds(pf_ppm, 1_000_000)
        if current_ua is not None and (
            current_ua[1] <= self.current_floor_ua or current_ua[0] > self.current_ceiling_ua
        ):
            return "outside_row"
        if pf_ppm is not None and pf_ppm[1] < self.minimum_pf_ppm:
            return "outside_row"
        if (
            current_ua is None
            or pf_ppm is None
            or current_ua[0] <= self.current_floor_ua
            or current_ua[1] > self.current_ceiling_ua
            or pf_ppm[0] < self.minimum_pf_ppm
        ):
            return "unresolved"
        return "passes_current_pf_screen"
