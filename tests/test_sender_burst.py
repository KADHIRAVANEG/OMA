from oma.sender_burst import Departure, max_weighted_overlap


def test_weighted_overlap_at_shared_boundaries():
    assert max_weighted_overlap([(0, 8, 64), (8, 8, 12), (9, 20, 50)]) == 76
    assert max_weighted_overlap([(10, 9, 100), (0, 0, 1)]) == 1
    assert max_weighted_overlap([]) == 0


def test_event_at_right_edge_is_excluded():
    assert Departure("k", 1000, 1000, 20).starts(1000, certain=True) == (1, 1000, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=False) == (-1, 1002, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=True) == (3, 998, 20)
