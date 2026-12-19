from fractions import Fraction as F
from itertools import product

import pytest

from oma.directional_calibration import interaction_w


def test_interaction_bounds_match_all_corners():
    terms = (F(2), F(3)), (F(5), F(7)), (F(6), F(10)), (F(13), F(29))
    corners = [a - b - c + d for a, b, c, d in product(*terms)]
    assert interaction_w(*terms) == (min(corners), max(corners)) == (F(-2), F(21))


def test_interaction_rejects_reversed_power():
    with pytest.raises(ValueError, match="power bounds"):
        interaction_w((F(2), F(1)), *((F(1), F(2)),) * 3)
