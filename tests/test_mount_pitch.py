import pytest

from oma.mount_pitch import Center, Mount, Obstruction, screen_mount_pitch


def pair(pin_pitch: int, error: int = 0) -> tuple[Mount, ...]:
    return (
        Mount("A", Center(0, 0, error), Center(0, 30, error), 2700, 2500),
        Mount("B", Center(58000, 0, error), Center(0, 30 + pin_pitch, error), 2700, 2500),
    )


@pytest.mark.parametrize(
    ("pin_pitch", "expected"),
    [(57799, "hole_pitch_larger"), (58201, "pin_pitch_larger")],
)
def test_pitch_mismatch_even_when_both_pins_fit_individually(pin_pitch, expected):
    assert screen_mount_pitch(pair(pin_pitch)) == (Obstruction(("A", "B"), expected),)


@pytest.mark.parametrize("pitch", [57800, 58000, 58200])
def test_rotation_translation_and_exact_clearance_boundary_are_not_rejected(pitch):
    assert screen_mount_pitch(pair(pitch)) == ()


def test_center_error_enlarges_allowed_difference():
    assert screen_mount_pitch(pair(58300, 25)) == ()
    assert screen_mount_pitch(pair(58301, 25))[0].reason == "pin_pitch_larger"


def test_non_axis_aligned_pitches_use_euclidean_distance():
    mounts = (
        Mount("P", Center(0, 0), Center(0, 0), 2701, 2700),
        Mount("Q", Center(30, 40), Center(49, 0), 2701, 2700),
    )
    assert screen_mount_pitch(mounts) == ()
    changed = (mounts[0], Mount("Q", Center(30, 40), Center(49, 1), 2700, 2700))
    assert screen_mount_pitch(changed)[0].reason == "hole_pitch_larger"


def test_diameter_can_reject_a_single_mount():
    mount = Mount("A", Center(0, 0), Center(0, 0), 2699, 2700)
    assert screen_mount_pitch((mount,)) == (Obstruction(("A",), "diameter"),)


def test_duplicate_label_and_invalid_dimensions_are_rejected():
    mount = pair(58000)[0]
    with pytest.raises(ValueError, match="distinct labels"):
        screen_mount_pitch((mount, mount))
    with pytest.raises(ValueError, match="nonnegative"):
        Center(0, 0, -1)
    with pytest.raises(ValueError, match="positive"):
        Mount("A", Center(0, 0), Center(0, 0), 0, 2700)
