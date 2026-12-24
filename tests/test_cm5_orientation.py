"""Nominal orientation and committed fit-gauge readback, not physical measurement."""

import ast
import base64
import collections
import math
import re
import struct
import zlib
from pathlib import Path

import pytest

from oma.cm5_orientation import (
    FRONT_LANDMARKS_UM,
    MOUNTS,
    REAR_BUTTON_UM,
    half_turn_about_stock_mount_center,
    wrong_pose_envelope_um,
)

ROOT = Path(__file__).resolve().parents[1]


def test_nominal_mount_labels_match_blender_generator_without_importing_bpy():
    tree = ast.parse((ROOT / "cad/cm5-fit/build_fit_plate.py").read_text())
    source = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "BOARD_HOLES" for t in node.targets)
    )
    assert {(m.x_um, m.y_um) for m in MOUNTS} == {(x * 1000, y * 1000) for x, y in source}
    assert {m.vendor_id for m in MOUNTS if m.chassis_mount} == {"H1", "H6", "H7", "H8"}
    assert {m.vendor_id for m in MOUNTS if not m.chassis_mount} == {"H2", "H3", "H4", "H5"}


def test_unlabelled_mount_rectangle_can_match_wrong_pose_but_datum_does_not():
    mounts = {(m.x_um, m.y_um) for m in MOUNTS if m.chassis_mount}
    turned = {half_turn_about_stock_mount_center(x, y) for x, y in mounts}
    assert turned == mounts
    assert wrong_pose_envelope_um() == (-16500, 143500, -5000, 85000)
    # An unlabelled reflection also preserves all posts; neither pose preserves
    # the front HDMI witness and component-side handedness.
    assert {(143500 - x, y) for x, y in mounts} == mounts
    front = FRONT_LANDMARKS_UM["J22_HDMI"]
    assert half_turn_about_stock_mount_center(*front) != front
    assert 143500 - front[0] != front[0]
    assert REAR_BUTTON_UM[1] > 80000
    assert all(y < 10000 for _, y in FRONT_LANDMARKS_UM.values())


def distance_to_segment(x, y, endpoints):
    (ax, ay, _), (bx, by, _) = endpoints
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx**2 + dy**2)))
    return math.hypot(x - (ax + t * dx), y - (ay + t * dy))


def test_committed_binary_stl_has_actual_bottom_plane_openings():
    blob = (ROOT / "cad/cm5-fit/oma-cm5io-r2-fit.stl").read_bytes()
    triangles = struct.unpack_from("<I", blob, 80)[0]
    assert triangles == 1788
    assert len(blob) == 84 + 50 * triangles == 89484
    edges = collections.Counter()
    vertices = []
    for idx in range(triangles):
        row = struct.unpack_from("<12fH", blob, 84 + 50 * idx)
        tri = [tuple(row[3 + k : 6 + k]) for k in (0, 3, 6)]
        vertices.extend(tri)
        if all(abs(v[2]) < 1e-7 for v in tri):
            for a, b in zip(tri, tri[1:] + tri[:1], strict=True):
                edges[tuple(sorted((a, b)))] += 1
    assert [min(v[i] for v in vertices) for i in range(3)] == pytest.approx([0, 0, 0])
    assert [max(v[i] for v in vertices) for i in range(3)] == pytest.approx([160, 90, 1.6])
    boundary = [edge for edge, count in edges.items() if count == 1]
    for datum in MOUNTS:
        x, y = datum.x_um / 1000, datum.y_um / 1000
        # Independently measure center-to-segment, not vertex-to-vertex.
        diameter = 2 * min(distance_to_segment(x, y, segment) for segment in boundary)
        assert diameter == pytest.approx(2.7 * math.cos(math.pi / 48), abs=1e-5)
        nearby = [e for e in boundary if all(1.3 < math.hypot(v[0] - x, v[1] - y) < 1.4 for v in e)]
        assert len(nearby) >= 48


def test_pdf_operator_card_has_a4_page_and_true_size_vector_scale():
    # Inspect ReportLab content using stdlib decoders: no PDF tool dependency in CI.
    blob = (ROOT / "docs/mechanical/OMA-CM5-R2-ORIENTATION-CARD.pdf").read_bytes()
    page = re.search(rb"/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]", blob)
    assert page is not None
    assert [float(v) * 25.4 / 72 for v in page.groups()] == pytest.approx([297, 210])
    stream = re.search(rb"stream\r?\n(.*?)endstream", blob, re.S)
    assert stream is not None
    content = zlib.decompress(base64.a85decode(stream[1].strip(), adobe=True)).decode("ascii")
    assert "2.834646 0 0 2.834646 0 0 cm" in content
    assert "n 216 89 50 50 re S" in content
    # Independent bounding extrema from rounded-rectangle path.
    assert "178 143.5 l" in content and "18 60.5 l" in content
    assert "174.5 57 l" in content and "21.5 147 l" in content
    assert "TOP FACE" in content and "FRONT-LEFT WITNESS" in content
    for mount in MOUNTS:
        assert f"({mount.paper_id}/{mount.vendor_id})" in content
