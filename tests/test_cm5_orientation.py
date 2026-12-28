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


def connected_vertex_groups(edges):
    neighbors = collections.defaultdict(set)
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    remaining = set(neighbors)
    groups = []
    while remaining:
        group = {remaining.pop()}
        pending = list(group)
        while pending:
            new = neighbors[pending.pop()] & remaining
            pending.extend(new)
            group.update(new)
            remaining.difference_update(new)
        groups.append(group)
    return groups


def check_fit_solid(blob):
    triangles = struct.unpack_from("<I", blob, 80)[0]
    assert triangles == 1788
    assert len(blob) == 84 + 50 * triangles == 89484
    vertices = set()
    edges = collections.Counter()
    directed = collections.Counter()
    face_edges = {0: collections.Counter(), 1.6: collections.Counter()}
    volume_terms = []
    for idx in range(triangles):
        row = struct.unpack_from("<12fH", blob, 84 + 50 * idx)
        tri = [tuple(row[3 + k : 6 + k]) for k in (0, 3, 6)]
        assert len(set(tri)) == 3
        vertices.update(tri)
        a, b, c = tri
        cross = (
            b[1] * c[2] - b[2] * c[1],
            b[2] * c[0] - b[0] * c[2],
            b[0] * c[1] - b[1] * c[0],
        )
        volume_terms.append(sum(x * y for x, y in zip(a, cross, strict=True)) / 6)
        for a, b in zip(tri, tri[1:] + tri[:1], strict=True):
            edge = tuple(sorted((a, b)))
            edges[edge] += 1
            directed[a, b] += 1
            for z, face in face_edges.items():
                if all(abs(v[2] - z) < 1e-6 for v in tri):
                    face[edge] += 1

    assert [min(v[i] for v in vertices) for i in range(3)] == pytest.approx([0, 0, 0])
    assert [max(v[i] for v in vertices) for i in range(3)] == pytest.approx([160, 90, 1.6])
    assert set(edges.values()) == {2}
    assert all(directed[a, b] == directed[b, a] == 1 for a, b in edges), "edge winding"
    assert len(connected_vertex_groups(edges)) == 1
    assert len(vertices) - len(edges) + triangles == -14

    # The generator uses 12 straight segments per rounded corner and
    # 48 per inscribed hole. Compare the signed volume to the independent
    # planar polygon area times nominal thickness, using vertex coordinates
    # rather than trusting STL normal fields.
    step = math.pi / 24
    rounded_area = 160 * 90 - 4 * 3.5**2 + 4 * 0.5 * 12 * 3.5**2 * math.sin(step)
    hole_area = 0.5 * 48 * 1.35**2 * math.sin(step)
    volume = math.fsum(volume_terms)
    assert volume > 0, "outward winding"
    assert volume == pytest.approx((rounded_area - 8 * hole_area) * 1.6, abs=0.002, rel=0)

    for face in face_edges.values():
        assert set(face.values()) <= {1, 2}
        boundary = [edge for edge, count in face.items() if count == 1]
        incidence = collections.Counter(v for edge in boundary for v in edge)
        assert set(incidence.values()) == {2}
        loops = connected_vertex_groups(boundary)
        assert len(loops) == 9
        matched_loops = set()
        for datum in MOUNTS:
            x, y = datum.x_um / 1000, datum.y_um / 1000
            # Each mount belongs to a distinct boundary loop, not simply
            # whichever line segment happens to be nearest its center.
            matches = [
                i
                for i, loop in enumerate(loops)
                if all(1.3 < math.hypot(v[0] - x, v[1] - y) < 1.4 for v in loop)
            ]
            assert len(matches) == 1
            matched_loops.add(matches[0])
            loop = loops[matches[0]]
            nearby = [edge for edge in boundary if set(edge) <= loop]
            diameter = 2 * min(distance_to_segment(x, y, edge) for edge in nearby)
            assert diameter == pytest.approx(2.7 * math.cos(math.pi / 48), abs=1e-5)
            assert len(nearby) >= 48
        assert len(matched_loops) == 8


def test_committed_binary_stl_has_closed_oriented_solid_and_both_face_openings():
    check_fit_solid((ROOT / "cad/cm5-fit/oma-cm5io-r2-fit.stl").read_bytes())


@pytest.mark.parametrize(
    ("reverse_all", "error"),
    [(False, "edge winding"), (True, "outward winding")],
)
def test_fit_solid_rejects_local_or_global_winding_reversal(reverse_all, error):
    # Both corruptions leave all vertex positions, dimensions, bottom
    # hole boundaries and undirected edges unchanged.
    blob = bytearray((ROOT / "cad/cm5-fit/oma-cm5io-r2-fit.stl").read_bytes())
    triangles = struct.unpack_from("<I", blob, 80)[0]
    for i in range(triangles if reverse_all else 1):
        offset = 84 + 50 * i + 12
        blob[offset + 12 : offset + 24], blob[offset + 24 : offset + 36] = (
            blob[offset + 24 : offset + 36],
            blob[offset + 12 : offset + 24],
        )
    with pytest.raises(AssertionError, match=error):
        check_fit_solid(blob)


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
