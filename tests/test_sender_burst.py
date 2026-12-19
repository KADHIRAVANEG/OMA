from oma.sender_burst import max_weighted_overlap


def test_weighted_overlap_at_shared_boundaries():
    assert max_weighted_overlap([(0, 8, 64), (8, 8, 12), (9, 20, 50)]) == 76
    assert max_weighted_overlap([(10, 9, 100), (0, 0, 1)]) == 1
    assert max_weighted_overlap([]) == 0
