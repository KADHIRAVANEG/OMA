from fractions import Fraction as Q
from itertools import product

from oma.optical_window import (
    PassivePath,
    Rail,
    Receiver,
    guaranteed_nominal_pad,
    guaranteed_reach,
)


def test_solved_reach_and_pad_bands_agree_with_direct_corner_check():
    for launch, loss, slope, reserve in product(
        [Rail(-4, -2), Rail(-2, -1), Rail(-3, -3)],
        [Rail(0, 0), Rail(0, 1), Rail(1, 2)],
        [Rail(0, 0), Rail(0, 4), Rail(2, 4), Rail(4, 4)],
        [Q(0), Q(1, 2), Q(2)],
    ):
        path = PassivePath(loss, slope)
        rx = Receiver(Rail(-9, -8), Rail(-4, -3), reserve, reserve)
        reach = guaranteed_reach(launch, path, rx)

        def valid(
            distance, nominal, tolerance, *, launch=launch, loss=loss, slope=slope, reserve=reserve
        ):
            return all(
                limit_low + reserve <= tx - fixed - rate * distance - pad <= limit_high - reserve
                for tx, fixed, rate, pad, limit_low, limit_high in product(
                    (launch.lo, launch.hi),
                    (loss.lo, loss.hi),
                    (slope.lo, slope.hi),
                    (nominal - tolerance, nominal + tolerance),
                    (-9, -8),
                    (-4, -3),
                )
            )

        for d in map(lambda n: Q(n, 8), range(21)):
            in_reach = (
                reach is not None
                and reach.minimum_m <= d
                and (reach.maximum_m is None or d <= reach.maximum_m)
            )
            assert in_reach == valid(d, Q(0), Q(0))
            tolerance = Q(1, 4)
            band = guaranteed_nominal_pad(
                launch, path, rx, distance_m=d, symmetric_tolerance_db=tolerance
            )
            for p in map(lambda n: Q(n, 4), range(1, 23)):
                assert (band is not None and band.lo <= p <= band.hi) == valid(d, p, tolerance)
