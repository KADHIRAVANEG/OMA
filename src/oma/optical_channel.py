"""Independent optical channel-insertion-loss qualification."""

from dataclasses import dataclass
from typing import Literal

from oma.optical_window import Exact, Gate, Rail, Receiver, RxCheck, check_received, received_dbm


def channel_margin(loss_db: Rail, maximum_db: Exact) -> Rail:
    """Channel loss is a separate inequality, at the declared reference planes."""
    limit = Rail(maximum_db, maximum_db)
    if loss_db.lo < 0 or limit.lo < 0:
        raise ValueError("passive loss and its limit must be nonnegative")
    return Rail(limit.lo - loss_db.hi, limit.hi - loss_db.lo)


def _present(value: str) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.strip() == value


@dataclass(frozen=True)
class ChannelScope:
    optics: str
    service: str
    fiber: str
    reference_planes: str
    operating_profile: str

    def __post_init__(self) -> None:
        if not all(
            _present(x)
            for x in (
                self.optics,
                self.service,
                self.fiber,
                self.reference_planes,
                self.operating_profile,
            )
        ):
            raise ValueError("channel scope requires optic, service, fiber, planes and profile")


@dataclass(frozen=True)
class Allowance:
    scope: ChannelScope
    applicable_distance_m: Rail
    maximum_loss_db: Exact
    source: str

    def __post_init__(self) -> None:
        channel_margin(Rail(0, 0), self.maximum_loss_db)
        if self.applicable_distance_m.lo < 0 or not _present(self.source):
            raise ValueError("allowance requires a nonnegative distance scope and source")


@dataclass(frozen=True)
class Route:
    scope: ChannelScope
    length_m: Rail
    loss_db: Rail
    loss_source: str

    def __post_init__(self) -> None:
        channel_margin(self.loss_db, 0)
        if self.length_m.lo < 0 or not _present(self.loss_source):
            raise ValueError("route requires nonnegative lengths and loss provenance")


type Reason = Literal[
    "no_allowance",
    "configuration_mismatch",
    "distance_not_covered",
    "margin_within",
    "margin_outside",
    "margin_straddles",
]


@dataclass(frozen=True)
class ChannelCheck:
    state: Gate
    reason: Reason
    margin_db: Rail | None


def check_channel(route: Route, allowance: Allowance | None) -> ChannelCheck:
    if allowance is None:
        return ChannelCheck("unresolved", "no_allowance", None)
    if route.scope != allowance.scope:
        return ChannelCheck("unresolved", "configuration_mismatch", None)
    span = allowance.applicable_distance_m
    if not span.lo <= route.length_m.lo <= route.length_m.hi <= span.hi:
        return ChannelCheck("unresolved", "distance_not_covered", None)
    margin = channel_margin(route.loss_db, allowance.maximum_loss_db)
    if margin.lo >= 0:
        return ChannelCheck("within_declared_bounds", "margin_within", margin)
    if margin.hi < 0:
        return ChannelCheck("outside_declared_bounds", "margin_outside", margin)
    return ChannelCheck("unresolved", "margin_straddles", margin)


def combine_gates(*states: Gate) -> Gate:
    """A positive result requires every independently applicable criterion."""
    if not states:
        raise ValueError("a qualification requires at least one gate")
    if "outside_declared_bounds" in states:
        return "outside_declared_bounds"
    if "unresolved" in states:
        return "unresolved"
    return "within_declared_bounds"


@dataclass(frozen=True)
class DirectionCheck:
    receiver: RxCheck
    channel: ChannelCheck
    joint_loss_state: Literal["not_applicable", "empty", "nonempty"]
    optimistic_common_loss_db: Rail | None

    @property
    def overall(self) -> Gate:
        if self.joint_loss_state == "empty":
            return "outside_declared_bounds"
        return combine_gates(self.receiver.overall, self.channel.state)


def assess_direction(
    launch_dbm: Rail, receiver: Receiver, route: Route, allowance: Allowance | None
) -> DirectionCheck:
    """Use a single passive loss interval in both scalar calculations."""
    rx = check_received(received_dbm(launch_dbm, route.loss_db), receiver)
    channel = check_channel(route, allowance)
    if allowance is None or channel.margin_db is None:
        return DirectionCheck(rx, channel, "not_applicable", None)
    # Necessary possible-loss interval, using optimistic receiver/launch corners.
    # This is not a guarantee, and may overstate feasibility if inputs covary.
    lo = max(route.loss_db.lo, launch_dbm.lo - receiver.bright_limit.hi)
    hi = min(route.loss_db.hi, allowance.maximum_loss_db, launch_dbm.hi - receiver.weak_limit.lo)
    if lo > hi or receiver.weak_limit.lo > receiver.bright_limit.hi:
        return DirectionCheck(rx, channel, "empty", None)
    return DirectionCheck(rx, channel, "nonempty", Rail(lo, hi))


@dataclass(frozen=True)
class Direction:
    launch_dbm: Rail
    receiver: Receiver
    route: Route
    allowance: Allowance | None

    def evaluate(self) -> DirectionCheck:
        return assess_direction(self.launch_dbm, self.receiver, self.route, self.allowance)


@dataclass(frozen=True)
class DuplexCheck:
    ab: DirectionCheck
    ba: DirectionCheck

    @property
    def overall(self) -> Gate:
        return combine_gates(self.ab.overall, self.ba.overall)


def assess_duplex(ab: Direction, ba: Direction) -> DuplexCheck:
    """Do not average opposing directional losses or borrow their spare margins."""
    return DuplexCheck(ab.evaluate(), ba.evaluate())
