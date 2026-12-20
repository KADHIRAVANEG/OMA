"""Offline AC supply evidence for one matched Gigabit pilot block."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from oma.meter_aperture import Bounds


@dataclass(frozen=True)
class SupplyPlane:
    """Declared source, meter input, time epoch, and acquisition mode."""

    source: str
    input_id: str
    epoch: str
    mode: str

    def __post_init__(self) -> None:
        if any(not field.strip() for field in (self.source, self.input_id, self.epoch, self.mode)):
            raise ValueError("missing supply-plane identity")


@dataclass(frozen=True)
class Leg:
    """One accepted power window and its supply summary on the same support."""

    capture: str
    plane: SupplyPlane
    power_window_us: Bounds
    power_uw: Bounds
    supply_window_us: Bounds | None
    supply_evidence: str | None
    mean_rms_mv: Bounds | None
    mean_freq_mhz: Bounds | None

    def __post_init__(self) -> None:
        span = self.power_window_us
        if not self.capture.strip() or span.lower < 0 or span.lower == span.upper:
            raise ValueError("invalid capture identity or power window")
        if self.power_uw.lower < 0:
            raise ValueError("total active power cannot be negative")
        if self.supply_evidence is not None and not self.supply_evidence.strip():
            raise ValueError("empty supply evidence identity")
        if self.supply_window_us is not None:
            supply = self.supply_window_us
            if supply.lower < 0 or supply.lower == supply.upper:
                raise ValueError("invalid supply window")
        for reading in (self.mean_rms_mv, self.mean_freq_mhz):
            if reading is not None and reading.lower <= 0:
                raise ValueError("AC summary bounds must be positive")

    @property
    def coextensive(self) -> bool:
        """No whole-window inference from a narrower or unattested supply record."""
        return self.supply_evidence is not None and self.supply_window_us == self.power_window_us


@dataclass(frozen=True)
class Block:
    """Fixed chronological roster; A is reference and B is candidate."""

    order: Literal["ABBA", "BAAB"]
    captures: tuple[str, str, str, str]
    legs: tuple[Leg, Leg, Leg, Leg]

    def __post_init__(self) -> None:
        if self.order not in ("ABBA", "BAAB"):
            raise ValueError("expected an ABBA or BAAB block")
        if len(set(self.captures)) != 4 or tuple(x.capture for x in self.legs) != self.captures:
            raise ValueError("capture IDs must follow the declared roster")
        if any(x.plane.epoch != self.legs[0].plane.epoch for x in self.legs):
            raise ValueError("clock epochs must agree")
        spans = tuple(x.power_window_us for x in self.legs)
        if any(a.upper > b.lower for a, b in zip(spans, spans[1:], strict=False)):
            raise ValueError("accepted power windows must be chronological and disjoint")
        ids = [x.supply_evidence for x in self.legs if x.supply_evidence is not None]
        if len(ids) != len(set(ids)):
            raise ValueError("supply exports must not be reused across legs")

    @property
    def same_plane(self) -> bool:
        return all(x.plane == self.legs[0].plane for x in self.legs)


def contrast(order: str, values: tuple[Bounds, ...]) -> tuple[Fraction, Fraction]:
    """Equal-leg-weight signed B-minus-A interval; not pooled energy."""
    if order not in ("ABBA", "BAAB") or len(values) != 4:
        raise ValueError("expected four values in ABBA or BAAB order")
    a = [x for side, x in zip(order, values, strict=True) if side == "A"]
    b = [x for side, x in zip(order, values, strict=True) if side == "B"]
    return (
        Fraction(sum(x.lower for x in b) - sum(x.upper for x in a), 2),
        Fraction(sum(x.upper for x in b) - sum(x.lower for x in a), 2),
    )


def midpoint_shift_us(block: Block) -> Fraction:
    """Difference of mean capture midpoints; not cancellation of other covariates."""
    doubled = tuple(
        Bounds(
            x.power_window_us.lower + x.power_window_us.upper,
            x.power_window_us.lower + x.power_window_us.upper,
        )
        for x in block.legs
    )
    return contrast(block.order, doubled)[0] / 2


@dataclass(frozen=True)
class Screen:
    status: Literal["within", "different", "unresolved", "unknown"]
    difference: tuple[Fraction, Fraction] | None


def mean_screen(block: Block, quantity: Literal["voltage", "frequency"], limit: int) -> Screen:
    """Screen the contrast in window means, not waveform or within-window stability."""
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a predeclared nonnegative integer")
    values: list[Bounds] = []
    for leg in block.legs:
        value = leg.mean_rms_mv if quantity == "voltage" else leg.mean_freq_mhz
        if not block.same_plane or not leg.coextensive or value is None:
            return Screen("unknown", None)
        values.append(value)
    delta = contrast(block.order, tuple(values))
    lo, hi = delta
    if -limit <= lo <= hi <= limit:
        return Screen("within", delta)
    if hi < -limit or lo > limit:
        return Screen("different", delta)
    return Screen("unresolved", delta)


def worst_pair_screen(
    block: Block, quantity: Literal["voltage", "frequency"], limit: int
) -> Screen:
    """Bound the largest absolute A/B mean difference; cancellation is not equivalence."""
    known = mean_screen(block, quantity, limit)
    if known.difference is None:
        return Screen("unknown", None)
    aa: list[Bounds] = []
    bb: list[Bounds] = []
    for side, leg in zip(block.order, block.legs, strict=True):
        value = leg.mean_rms_mv if quantity == "voltage" else leg.mean_freq_mhz
        assert value is not None
        (aa if side == "A" else bb).append(value)
    pairs = [(a.lower - b.upper, a.upper - b.lower) for a in aa for b in bb]
    low = Fraction(max(max(0, lo, -hi) for lo, hi in pairs))
    high = Fraction(max(max(abs(lo), abs(hi)) for lo, hi in pairs))
    return Screen(
        "within" if high <= limit else "different" if low > limit else "unresolved",
        (low, high),
    )


@dataclass(frozen=True)
class AffineBound:
    """External contextual slope, not fitted to the four comparison legs."""

    plane: SupplyPlane
    basis: str
    domain_mv: Bounds
    slope_uw_per_v: Bounds

    def __post_init__(self) -> None:
        if not self.basis.strip() or self.domain_mv.lower <= 0:
            raise ValueError("an identified external basis and positive model domain are required")


def affine_what_if(
    block: Block, model: AffineBound, frequency_limit_mhz: int
) -> tuple[Fraction, Fraction] | None:
    """Remove only a common affine voltage term, conditional on the stated model."""
    if (
        model.plane != block.legs[0].plane
        or model.basis in {x.supply_evidence for x in block.legs}
        or model.basis in block.captures
        or worst_pair_screen(block, "frequency", frequency_limit_mhz).status != "within"
    ):
        return None
    voltage = mean_screen(block, "voltage", 0).difference
    if voltage is None:
        return None
    for leg in block.legs:
        value = leg.mean_rms_mv
        assert value is not None
        if not model.domain_mv.lower <= value.lower <= value.upper <= model.domain_mv.upper:
            return None
    p = contrast(block.order, tuple(x.power_uw for x in block.legs))
    terms = [
        dv * k / 1000
        for dv in voltage
        for k in (model.slope_uw_per_v.lower, model.slope_uw_per_v.upper)
    ]
    return p[0] - max(terms), p[1] - min(terms)
