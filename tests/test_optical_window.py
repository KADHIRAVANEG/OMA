from fractions import Fraction as Q

import pytest

from oma.optical_window import PassivePath, Rail, received_dbm


def test_passive_path_and_received_power_keep_the_correct_corners():
    path = PassivePath(Rail(1, 2), Rail(2, 3))
    loss = path.loss_at(Q(1, 2), pad_db=Rail(Q(1, 10), Q(1, 5)))
    assert loss == Rail(Q(21, 10), Q(37, 10))
    assert received_dbm(Rail(-5, -2), loss) == Rail(Q(-87, 10), Q(-41, 10))


def test_nonphysical_loss_values_and_floats_are_rejected():
    with pytest.raises(ValueError, match="nonnegative"):
        PassivePath(Rail(-1, 2), Rail(2, 3))
    with pytest.raises(ValueError, match="nonnegative"):
        received_dbm(Rail(0, 1), Rail(-1, 0))
    with pytest.raises(ValueError, match="exact"):
        Rail(-1.0, 0)
