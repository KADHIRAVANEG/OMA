from dataclasses import replace

import pytest

from oma.mount_pitch import (
    Center,
    FourMountObstruction,
    Mount,
    screen_four_mount_vectors,
    screen_mount_pitch,
)

_CENTERS = ((11000, 8000), (132500, 8000), (132500, 77000), (11000, 77000))


def rectangle(*, shift_x=95, shift_y=95, error=10, diameter_gap=200):
    return tuple(
        Mount(
            label,
            Center(x, y, error),
            Center(x + sign * shift_x, y + sign * shift_y, error),
            2500 + diameter_gap,
            2500,
        )
        for (x, y), label, sign in zip(_CENTERS, "ABCD", (1, -1, 1, -1), strict=True)
    )


def test_pairwise_pass_does_not_mean_four_mounts_are_feasible():
    mounts = rectangle()
    assert screen_mount_pitch(mounts) == ()
    assert screen_four_mount_vectors(mounts) == (
        FourMountObstruction(("A", "C"), ("B", "D"), "pin_vector_larger"),
    )
    # Squared norms in undoubled units: 380^2+380^2 > 480^2.
    assert 380**2 + 380**2 > 480**2


def test_common_translation_rotation_and_reflection_leave_vector_result_unchanged():
    mounts = rectangle()
    for transform in (
        lambda c: Center(c.x + 1500, c.y - 300, c.error),
        lambda c: Center(-c.y, c.x, c.error),
        lambda c: Center(-c.x, c.y, c.error),
    ):
        transformed = tuple(replace(m, pin=transform(m.pin)) for m in mounts)
        assert screen_four_mount_vectors(transformed) == screen_four_mount_vectors(mounts)
    nominal = rectangle(shift_x=0, shift_y=0)
    rotated = tuple(replace(m, pin=Center(-m.pin.y + 300, m.pin.x, m.pin.error)) for m in nominal)
    assert screen_four_mount_vectors(rotated) == ()


def test_clearance_equality_is_not_rejected_and_half_micrometres_are_exact():
    boundary = rectangle(shift_x=100, shift_y=0, error=0)
    assert screen_four_mount_vectors(boundary) == ()
    increased = (
        replace(boundary[0], pin=replace(boundary[0].pin, x=boundary[0].pin.x + 1)),
        *boundary[1:],
    )
    assert FourMountObstruction(
        ("A", "C"), ("B", "D"), "pin_vector_larger"
    ) in screen_four_mount_vectors(increased)
    # Fractional radial clearances are not rounded here: four
    # 1-micrometre diameter gaps allow exactly 2 micrometres in the sum.
    tiny = rectangle(shift_x=0, shift_y=0, error=0, diameter_gap=1)
    at_limit = (replace(tiny[0], pin=replace(tiny[0].pin, x=tiny[0].pin.x + 2)), *tiny[1:])
    assert screen_four_mount_vectors(at_limit) == ()
    outside = (replace(tiny[0], pin=replace(tiny[0].pin, x=tiny[0].pin.x + 3)), *tiny[1:])
    assert screen_four_mount_vectors(outside)


def test_reversed_vector_direction_and_input_gate():
    mounts = rectangle()
    exchanged = tuple(replace(m, hole=m.pin, pin=m.hole) for m in mounts)
    assert screen_four_mount_vectors(exchanged) == (
        FourMountObstruction(("A", "C"), ("B", "D"), "hole_vector_larger"),
    )
    with pytest.raises(ValueError, match="at least four"):
        screen_four_mount_vectors(mounts[:3])
    with pytest.raises(ValueError, match="distinct"):
        screen_four_mount_vectors((*mounts[:3], mounts[0]))
    with pytest.raises(ValueError, match="diameter"):
        screen_four_mount_vectors((replace(mounts[0], hole_diameter_upper=2499), *mounts[1:]))
