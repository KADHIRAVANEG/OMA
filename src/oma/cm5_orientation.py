"""Nominal CM5IO Rev 2 orientation datums for an unpopulated fit gauge.

Copyright © 2026 Kadhiravan EG. All Rights Reserved.
No physical fit, connector clearance or PCB release is established.
"""

from __future__ import annotations

from dataclasses import dataclass

WIDTH_UM = 160_000
HEIGHT_UM = 90_000
THICKNESS_UM = 1_600
CORNER_RADIUS_UM = 3_500
HOLE_DIAMETER_UM = 2_700


@dataclass(frozen=True)
class MountDatum:
    paper_id: str
    vendor_id: str
    x_um: int
    y_um: int
    chassis_mount: bool


# Coordinates are the pinned KiCad board top: x=X-79, y=160-Y, in mm.
# Keep legacy paper IDs from OMA-CM5-R2-PRINT-BLUEPRINT.pdf.
MOUNTS = (
    MountDatum("1", "H2", 3500, 3500, False),
    MountDatum("2", "H4", 61500, 3500, False),
    MountDatum("3", "H1", 11000, 8000, True),
    MountDatum("4", "H8", 132500, 8000, True),
    MountDatum("5", "H3", 3500, 52500, False),
    MountDatum("6", "H5", 61500, 52500, False),
    MountDatum("7", "H7", 11000, 77000, True),
    MountDatum("8", "H6", 132500, 77000, True),
)

# Footprint origins, not shells/cutouts or measured positions.
FRONT_LANDMARKS_UM = {
    "J22_HDMI": (23000, 9550),
    "J10_HDMI": (48000, 9550),
    "U3_RJ45": (74000, 9500),
    "J12_USB_A": (93000, 8550),
    "J11_USB_C": (108000, 2475),
}
REAR_BUTTON_UM = (27250, 87100)


def half_turn_about_stock_mount_center(x_um: int, y_um: int) -> tuple[int, int]:
    """Exact synthetic wrong pose, not a claim the actual board can be seated this way."""
    xs = [point.x_um for point in MOUNTS if point.chassis_mount]
    ys = [point.y_um for point in MOUNTS if point.chassis_mount]
    return min(xs) + max(xs) - x_um, min(ys) + max(ys) - y_um


def wrong_pose_envelope_um() -> tuple[int, int, int, int]:
    corners = (
        half_turn_about_stock_mount_center(0, 0),
        half_turn_about_stock_mount_center(WIDTH_UM, HEIGHT_UM),
    )
    return (
        min(x for x, _ in corners),
        max(x for x, _ in corners),
        min(y for _, y in corners),
        max(y for _, y in corners),
    )
