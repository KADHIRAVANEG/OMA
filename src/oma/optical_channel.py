"""Independent optical channel-insertion-loss qualification."""

from dataclasses import dataclass

from oma.optical_window import Exact, Rail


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
