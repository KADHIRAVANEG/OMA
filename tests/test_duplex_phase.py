from oma.duplex_phase import Event, peak_at_offset


def test_opposite_direction_events_can_coincide():
    a, b = (Event("sequence-1", 101, 64),), (Event("sequence-1", 100, 32),)
    assert peak_at_offset(a, b, 1, 1) == 96


def test_exact_width_is_not_same_window():
    a, b = (Event("a", 40, 20),), (Event("b", 140, 30),)
    assert peak_at_offset(a, b, 100, 0) == 30
    assert peak_at_offset(a, b, 100, -1) == 50
