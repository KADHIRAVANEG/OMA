"""Explicit interval coverage for energy recorded during a pilot window."""

from dataclasses import dataclass

from oma.paired_link import MICROS_PER_SECOND, IntegerBounds


@dataclass(frozen=True)
class MeterInterval:
    """Half-open support on one common clock, in integer microseconds."""

    start_us: int
    end_us: int

    def __post_init__(self) -> None:
        if type(self.start_us) is not int or type(self.end_us) is not int:
            raise ValueError("timestamps must be integer microseconds")
        if self.start_us >= self.end_us:
            raise ValueError("start must precede end")

    @property
    def duration_us(self) -> int:
        return self.end_us - self.start_us


def find_gaps(
    window: MeterInterval, supports: tuple[MeterInterval, ...]
) -> tuple[MeterInterval, ...]:
    """Find every gap; reject overlaps and supports not wholly inside the window."""
    cursor = window.start_us
    gaps = []
    for support in supports:
        if support.start_us < window.start_us or support.end_us > window.end_us:
            raise ValueError("bin must be wholly inside the target window; cannot prorate")
        if support.start_us < cursor:
            raise ValueError("bins overlap or are out of chronological order")
        if support.start_us > cursor:
            gaps.append(MeterInterval(cursor, support.start_us))
        cursor = support.end_us
    if cursor < window.end_us:
        gaps.append(MeterInterval(cursor, window.end_us))
    return tuple(gaps)


@dataclass(frozen=True)
class EnergyBin:
    """Measured integrated microjoules, not a point power poll."""

    support: MeterInterval
    energy_uj: IntegerBounds


@dataclass(frozen=True)
class Coverage:
    covered_us: int
    gaps: tuple[MeterInterval, ...]
    covered_energy_uj: IntegerBounds

    @property
    def missing_us(self) -> int:
        return sum(gap.duration_us for gap in self.gaps)


def assess_coverage(window: MeterInterval, bins: tuple[EnergyBin, ...]) -> Coverage:
    """Keep covered totals separate from any conclusion about total window energy."""
    gaps = find_gaps(window, tuple(item.support for item in bins))
    return Coverage(
        sum(item.support.duration_us for item in bins),
        gaps,
        IntegerBounds(
            sum(item.energy_uj.lo for item in bins),
            sum(item.energy_uj.hi for item in bins),
        ),
    )


def total_energy(
    coverage: Coverage, *, missing_power_uw: IntegerBounds | None = None
) -> IntegerBounds | None:
    """Return conservative window energy, or unknown for a gap with no justified bound."""
    measured = coverage.covered_energy_uj
    missing = coverage.missing_us
    if missing == 0:
        return measured
    if missing_power_uw is None:
        return None
    scale = MICROS_PER_SECOND
    low = missing_power_uw.lo * missing // scale
    high = (missing_power_uw.hi * missing + scale - 1) // scale
    return IntegerBounds(measured.lo + low, measured.hi + high)


def total_energy_by_gap(
    coverage: Coverage, *, power_by_gap_uw: dict[MeterInterval, IntegerBounds]
) -> IntegerBounds | None:
    """Use independently justified gap-specific limits; absent evidence leaves totals unknown."""
    expected = set(coverage.gaps)
    actual = set(power_by_gap_uw)
    if actual - expected:
        raise ValueError("gap-specific bounds refer to a non-gap interval")
    if expected - actual:
        return None
    lower = sum(gap.duration_us * power_by_gap_uw[gap].lo for gap in coverage.gaps)
    upper = sum(gap.duration_us * power_by_gap_uw[gap].hi for gap in coverage.gaps)
    scale = MICROS_PER_SECOND
    known = coverage.covered_energy_uj
    return IntegerBounds(known.lo + lower // scale, known.hi + (upper + scale - 1) // scale)
