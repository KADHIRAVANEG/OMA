"""Independent readback of the printable coupon mesh, not a physical print."""

import math
import struct
from collections import Counter, defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STL = ROOT / "cad/cm5-fit/oma-cm5-hole-coupon.stl"


def components(edges):
    adjacent = defaultdict(set)
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    remaining = set(adjacent)
    groups = []
    while remaining:
        group = {remaining.pop()}
        pending = list(group)
        while pending:
            new = adjacent[pending.pop()] & remaining
            group.update(new)
            pending.extend(new)
            remaining.difference_update(new)
        groups.append(group)
    return groups


def point_segment_distance(x, y, segment):
    (ax, ay, _), (bx, by, _) = segment
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def check_coupon_solid(blob):
    count = struct.unpack_from("<I", blob, 80)[0]
    assert count == 804
    assert len(blob) == 84 + 50 * count
    vertices = set()
    edges = Counter()
    directed = Counter()
    face_edges = {0: Counter(), 1.6: Counter()}
    volume_terms = []
    for i in range(count):
        row = struct.unpack_from("<12fH", blob, 84 + 50 * i)
        triangle = [tuple(row[3 + j : 6 + j]) for j in (0, 3, 6)]
        assert len(set(triangle)) == 3
        vertices.update(triangle)
        a, b, c = triangle
        cross = (
            b[1] * c[2] - b[2] * c[1],
            b[2] * c[0] - b[0] * c[2],
            b[0] * c[1] - b[1] * c[0],
        )
        volume_terms.append(sum(x * y for x, y in zip(a, cross, strict=True)) / 6)
        for a, b in zip(triangle, triangle[1:] + triangle[:1], strict=True):
            directed[a, b] += 1
            edge = tuple(sorted((a, b)))
            edges[edge] += 1
            for z, boundary in face_edges.items():
                if all(abs(v[2] - z) < 1e-6 for v in triangle):
                    boundary[edge] += 1
    assert [min(v[i] for v in vertices) for i in range(3)] == pytest.approx([0, 0, 0])
    assert [max(v[i] for v in vertices) for i in range(3)] == pytest.approx([44, 12, 1.6])
    assert set(edges.values()) == {2}
    assert all(directed[a, b] == directed[b, a] == 1 for a, b in edges)
    assert len(components(edges)) == 1
    assert len(vertices) - len(edges) + count == -6
    expected = 1.6 * (
        44 * 12 - sum(24 * (d / 2) ** 2 * math.sin(math.pi / 24) for d in (2.7, 2.8, 2.9, 3.0))
    )
    volume = math.fsum(volume_terms)
    assert volume > 0, "outward winding"
    assert volume == pytest.approx(expected, abs=0.0001, rel=0)
    for boundary in face_edges.values():
        outline = [edge for edge, incidence in boundary.items() if incidence == 1]
        # Outer perimeter plus four distinct openings on both faces.
        assert len(components(outline)) == 5
        for x, diameter in ((6, 2.7), (16, 2.8), (26, 2.9), (36, 3.0)):
            actual = 2 * min(point_segment_distance(x, 6, edge) for edge in outline)
            assert actual == pytest.approx(diameter * math.cos(math.pi / 48), abs=1e-5)
            # Boolean tessellation may split an original polygon edge.
            # Retain every original circumcircle vertex and the same minimum radius.
            nearby = {
                v
                for edge in outline
                for v in edge
                if abs(math.hypot(v[0] - x, v[1] - 6) - diameter / 2) < 1e-5
            }
            assert len(nearby) == 48


def test_coupon_is_closed_and_contains_four_nominal_through_openings():
    check_coupon_solid(STL.read_bytes())


def test_coupon_rejects_inverted_shell_despite_preserved_edge_orientation():
    blob = bytearray(STL.read_bytes())
    for i in range(struct.unpack_from("<I", blob, 80)[0]):
        offset = 84 + 50 * i + 12
        blob[offset + 12 : offset + 24], blob[offset + 24 : offset + 36] = (
            blob[offset + 24 : offset + 36],
            blob[offset + 12 : offset + 24],
        )
    with pytest.raises(AssertionError, match="outward winding"):
        check_coupon_solid(blob)
