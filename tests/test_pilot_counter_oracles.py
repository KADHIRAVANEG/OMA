from itertools import combinations, product

from oma.pilot_counter import (
    ReadTime,
    TrialTime,
    difference_modulo,
    read_placement,
    trial_event_bounds,
)


def test_modular_delta_matches_small_exhaustive_enumeration():
    for width in range(1, 5):
        modulus = 1 << width
        for before, after, limit in product(range(modulus), range(modulus), range(2 * modulus + 1)):
            possible = [n for n in range(limit + 1) if (before + n) % modulus == after]
            result = difference_modulo(before, after, width_bits=width, known_max=limit)
            if not possible:
                assert (result.status, result.events) == ("inconsistent", None)
            elif len(possible) == 1:
                assert (result.status, result.events) == ("exact", possible[0])
            else:
                assert (result.status, result.events) == ("ambiguous", None)


def test_projected_event_bounds_cover_every_small_ordered_read_realization():
    trial = TrialTime("synthetic", 2, 4)
    instants = tuple(range(7))
    placements = set()
    for b_lo, b_hi, a_lo, a_hi in product(instants, repeat=4):
        if not b_lo <= b_hi < a_lo <= a_hi:
            continue
        relation = read_placement(
            ReadTime("synthetic", b_lo, b_hi), ReadTime("synthetic", a_lo, a_hi), trial
        )
        placements.add(relation)
        for b, a in product(range(b_lo, b_hi + 1), range(a_lo, a_hi + 1)):
            for count in range(4):
                for arrivals in combinations(instants, count):
                    observed = sum(b < t <= a for t in arrivals)
                    actual = sum(trial.start_us < t <= trial.end_us for t in arrivals)
                    bounds = trial_event_bounds(observed, relation)
                    assert bounds.lo <= actual
                    if bounds.hi is not None:
                        assert actual <= bounds.hi
    assert placements == {"equal", "surrounds", "inside", "disjoint", "uncertain_overlap"}
