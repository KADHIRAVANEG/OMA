"""Independent optical channel-insertion-loss qualification."""

from oma.optical_window import Exact, Rail


def channel_margin(loss_db: Rail, maximum_db: Exact) -> Rail:
    """Channel loss is a separate inequality, at the declared reference planes."""
    limit = Rail(maximum_db, maximum_db)
    if loss_db.lo < 0 or limit.lo < 0:
        raise ValueError("passive loss and its limit must be nonnegative")
    return Rail(limit.lo - loss_db.hi, limit.hi - loss_db.lo)
