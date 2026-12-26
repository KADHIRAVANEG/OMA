"""Exact support-site control, independent of XY hole clearance."""

from dataclasses import replace

import pytest

from oma.mount_pitch import (
    Center,
    Mount,
    SupportSite,
    screen_four_mount_vectors,
    screen_four_support_heights,
    screen_mount_pitch,
)


def sites(heights=(0, 0, 120, 0), error=10):
    return tuple(
        SupportSite(label, x, y, height, error)
        for label, (x, y), height in zip(
            "ABCD",
            ((11000, 8000), (132500, 8000), (132500, 77000), (11000, 77000)),
            heights,
            strict=True,
        )
    )


def test_exact_xy_fit_can_still_reject_seating():
    supports = sites()
    mounts = tuple(Mount(s.label, Center(s.x, s.y), Center(s.x, s.y), 2700, 2500) for s in supports)
    assert screen_mount_pitch(mounts) == screen_four_mount_vectors(mounts) == ()
    check = screen_four_support_heights(supports, 30)
    assert check.state == "obstruction"
    assert (check.alternating_height, check.maximum_alternating_height) == (120, 100)
    # The nominal (error-free) limiting gaps reach a planar underside.
    gaps = (0, 60, 0, 60)
    a, b, c, d = (s.height + g for s, g in zip(supports, gaps, strict=True))
    assert a + c == b + d
    assert screen_four_support_heights(sites(error=0), 59).state == "obstruction"
    assert screen_four_support_heights(sites(error=0), 60).state == "no_obstruction"


def test_strict_error_budget_boundary_and_common_tilt():
    assert screen_four_support_heights(sites(), 39).state == "obstruction"
    assert screen_four_support_heights(sites(), 40).state == "no_obstruction"
    tilt = (0, 40, 120, 80)
    assert screen_four_support_heights(sites(tilt), 0).alternating_height == 0
    original = sites()
    shifted = tuple(
        replace(s, x=-s.y + 10, y=s.x - 10, height=s.height + t + 4000)
        for s, t in zip(original, tilt, strict=True)
    )
    assert screen_four_support_heights(shifted, 30) == screen_four_support_heights(original, 30)
    assert screen_four_support_heights(tuple(reversed(original)), 30).state == "obstruction"


def test_uncertain_shape_does_not_reject_by_rectangular_formula():
    a, b, c, d = sites()
    assert screen_four_support_heights((a, b, replace(c, x=c.x + 1), d), 30).state == (
        "geometry_unverified"
    )
    assert screen_four_support_heights((a, c, b, d), 30).state == "geometry_unverified"
    line = tuple(replace(s, x=i, y=0) for i, s in enumerate(sites()))
    assert screen_four_support_heights(line, 30).state == "geometry_unverified"


def test_invalid_bounds_and_labels():
    a, b, c, d = sites()
    with pytest.raises(ValueError):
        screen_four_support_heights((a, b, c, replace(d, label="A")), 30)
    with pytest.raises(ValueError):
        screen_four_support_heights(sites(), -1)
    with pytest.raises(ValueError):
        replace(a, height_error=-1)
    with pytest.raises(ValueError):
        replace(a, height=True)
