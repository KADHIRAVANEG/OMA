from oma.sender_burst import Departure, max_weighted_overlap, peak_bytes


def test_weighted_overlap_at_shared_boundaries():
    assert max_weighted_overlap([(0, 8, 64), (8, 8, 12), (9, 20, 50)]) == 76
    assert max_weighted_overlap([(10, 9, 100), (0, 0, 1)]) == 1
    assert max_weighted_overlap([]) == 0


def test_event_at_right_edge_is_excluded():
    assert Departure("k", 1000, 1000, 20).starts(1000, certain=True) == (1, 1000, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=False) == (-1, 1002, 20)
    assert Departure("k", 998, 1002, 20).starts(1000, certain=True) == (3, 998, 20)


def test_events_outside_any_same_window_do_not_sum():
    assert peak_bytes(
        (Departure("a", 2, 2, 10), Departure("b", 1002, 1002, 30)),
        start_us=0,
        stop_us=2000,
        width_us=1000,
    ) == (30, 30)


def test_endpoint_uncertainty_can_change_peak_without_changing_total():
    assert peak_bytes(
        (Departure("a", 0, 4, 10), Departure("b", 1000, 1004, 30)),
        start_us=0,
        stop_us=2000,
        width_us=1000,
    ) == (30, 40)
