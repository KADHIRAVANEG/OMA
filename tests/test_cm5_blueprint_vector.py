"""Read back the committed ReportLab blueprint's true-size vector coordinates.

This is deliberately a check of this simple two-page artifact, not a
general PDF interpreter or a claim about a physical printer.
"""

import base64
import math
import re
import zlib
from pathlib import Path

import pytest

from oma.cm5_orientation import (
    CORNER_RADIUS_UM,
    HEIGHT_UM,
    HOLE_DIAMETER_UM,
    MOUNTS,
    WIDTH_UM,
)

ROOT = Path(__file__).resolve().parents[1]
POINT_TO_MM = 25.4 / 72
TOL_MM = 0.001


def _page_one_stream(blob):
    records = re.findall(rb"(?ms)^(\d+) 0 obj\n(.*?)^endobj$", blob)
    objects = dict(records)
    assert len(objects) == len(records), "ambiguous object IDs"
    # Support the existing simple one-level ReportLab page tree only. The
    # catalog in the trailer must select that exact tree, and each of its
    # two ordered leaf references must point back to it.
    root = re.search(rb"(?s)trailer\s*<<.*?/Root (\d+) 0 R.*?>>", blob)
    assert root is not None
    catalog = objects[root[1]]
    assert b"/Type /Catalog" in catalog
    pages_ref = re.search(rb"/Pages (\d+) 0 R", catalog)
    assert pages_ref is not None
    tree_id = pages_ref[1]
    tree = objects[tree_id]
    assert re.search(rb"/Type /Pages\b", tree)
    assert b"/Count 2" in tree and b"/Parent" not in tree
    kids = re.search(rb"/Kids \[ (\d+) 0 R (\d+) 0 R \]", tree)
    assert kids is not None and kids[1] != kids[2]
    leaf_ids = {key for key, obj in objects.items() if re.search(rb"/Type /Page\b", obj)}
    assert leaf_ids == set(kids.groups())
    # CropBox is inheritable. For this artifact there must be none on
    # either the root or a leaf; the visible/print viewport is MediaBox.
    assert all(
        b"/CropBox" not in obj and b"/UserUnit" not in obj
        for obj in (tree, *(objects[key] for key in kids.groups()))
    )
    for key in kids.groups():
        page = objects[key]
        parent = re.search(rb"/Parent (\d+) 0 R", page)
        assert parent is not None and parent[1] == tree_id
        assert re.search(rb"/Rotate 0\b", page)
        media = re.search(rb"/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]", page)
        assert media is not None
        assert [float(v) * POINT_TO_MM for v in media.groups()] == pytest.approx(
            [297, 210], abs=TOL_MM
        )
    page = objects[kids[1]]
    contents = re.search(rb"/Contents (\d+) 0 R", page)
    assert contents is not None
    stream = re.search(rb"stream\n(.*?)endstream", objects[contents[1]], re.S)
    assert stream is not None
    return zlib.decompress(base64.a85decode(stream[1].strip(), adobe=True)).decode("ascii")


def _mm_pairs(path):
    values = [float(v) * POINT_TO_MM for v in re.findall(r"[-+]?\d+(?:\.\d+)?", path)]
    assert len(values) % 2 == 0
    return list(zip(values[::2], values[1::2], strict=True))


def _bounds(points):
    xs, ys = zip(*points, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def _check_true_size_vectors(content):
    # This particular generator uses absolute point coordinates and a single
    # identity transform. A future PDF with different graphics transforms
    # requires a revised readback, not silently assuming those are identity.
    # The known generator emits no clipping-path or external graphics-state
    # operators. Geometry can remain unchanged while a clip hides most of
    # the printed template; reject those unsupported content controls.
    assert not re.search(r"(?:^|\s)(?:W\*?|gs)(?=\s|$)", content)
    transforms = re.findall(r"(?:^|\n)([^\n]+?) cm\b", content)
    assert transforms == ["1 0 0 1 0 0"]
    paths = re.findall(r"(?m)^n\n((?:[^\n]+ [mlc]\n|h\n)+)S$", content)
    assert len(paths) == 9
    outline, *holes = paths
    assert outline.count(" c\n") == outline.count(" l\n") == 4
    x0, y0, x1, y1 = _bounds(_mm_pairs(outline))
    width, height, radius = (v / 1000 for v in (WIDTH_UM, HEIGHT_UM, CORNER_RADIUS_UM))
    assert (x1 - x0, y1 - y0) == pytest.approx((width, height), abs=TOL_MM)
    assert 0 <= x0 < x1 <= 297 and 0 <= y0 < y1 <= 210
    ends = [
        _mm_pairs(line)[-1] for line in outline.splitlines() if line.endswith((" m", " l", " c"))
    ]
    expected = [
        (radius, 0),
        (width - radius, 0),
        (width, radius),
        (width, height - radius),
        (width - radius, height),
        (radius, height),
        (0, height - radius),
        (0, radius),
        (radius, 0),
    ]
    for (x, y), offset in zip(ends, expected, strict=True):
        assert (x - x0, y - y0) == pytest.approx(offset, abs=TOL_MM)

    diameter = HOLE_DIAMETER_UM / 1000
    for path, mount in zip(holes, MOUNTS, strict=True):
        assert path.count(" c\n") == 4 and path.count(" m\n") == 1
        left, bottom, right, top = _bounds(_mm_pairs(path))
        assert (right - left, top - bottom) == pytest.approx((diameter, diameter), abs=TOL_MM)
        assert ((left + right) / 2 - x0, (bottom + top) / 2 - y0) == pytest.approx(
            (mount.x_um / 1000, mount.y_um / 1000), abs=TOL_MM
        )
        assert _mm_pairs(path)[0] == pytest.approx(_mm_pairs(path)[-1], abs=TOL_MM)

    square = re.findall(r"(?m)^n ([\d.]+ [\d.]+ [\d.]+ [\d.]+) re S$", content)
    assert len(square) == 1
    sx, sy, sw, sh = [float(v) * POINT_TO_MM for v in square[0].split()]
    assert (sw, sh) == pytest.approx((50, 50), abs=TOL_MM)
    assert sx >= x1 and sy >= 0 and sx + sw <= 297 and sy + sh <= 210


def test_true_size_blueprint_vectors():
    original = (ROOT / "docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf").read_bytes()
    content = _page_one_stream(original)
    _check_true_size_vectors(content)


@pytest.mark.parametrize(
    ("original", "modified"),
    [
        ("1 0 0 1 0 0 cm", "0.99 0 0 1 0 0 cm"),
        ("141.7323 141.7323 re", "140 141.7323 re"),
        ("93.11811 145.9843 m", "94.11811 145.9843 m"),
    ],
)
def test_readback_refuses_scale_and_hole_mutations(original, modified):
    blob = (ROOT / "docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf").read_bytes()
    content = _page_one_stream(blob)
    assert original in content
    with pytest.raises(AssertionError):
        _check_true_size_vectors(content.replace(original, modified, 1))


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        (b"/Count 2 /Kids", b"/CropBox [ 0 0 300 595.2756 ] /Count 2 /Kids"),
        (b"/Parent 9 0 R", b"/Parent 7 0 R"),
        (b"/Kids [ 4 0 R 6 0 R ]", b"/Kids [ 4 0 R 4 0 R ]"),
        (b"/MediaBox [ 0 0 841.8898 595.2756 ]", b"/MediaBox [ 0 0 300 595.2756 ]"),
    ],
)
def test_page_dictionary_refuses_ambiguous_or_clipped_viewport(original, replacement):
    blob = (ROOT / "docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf").read_bytes()
    assert original in blob
    # Dictionary-level negative fixtures for this narrow readback, not
    # rewritten valid PDFs with regenerated cross-reference offsets.
    with pytest.raises(AssertionError):
        _page_one_stream(blob.replace(original, replacement, 1))


@pytest.mark.parametrize("operator", ["W", "W*"])
def test_vector_readback_refuses_clipping_even_when_coordinates_match(operator):
    blob = (ROOT / "docs/mechanical/OMA-CM5-R2-PRINT-BLUEPRINT.pdf").read_bytes()
    content = _page_one_stream(blob)
    # Clip the entire page to a 300-point region. Vector geometry is
    # untouched, but it is not all visible or printable.
    modified = content.replace(
        "1 0 0 1 0 0 cm", f"1 0 0 1 0 0 cm\nn 0 0 300 595 re {operator} n", 1
    )
    with pytest.raises(AssertionError):
        _check_true_size_vectors(modified)


def test_paper_skew_preserves_axis_scale_but_splits_stock_diagonals():
    # Synthetic affine map, not a measurement of a printer.
    angle = math.radians(0.1)

    def skew(point):
        x, y = point
        return x + y * math.sin(angle), y * math.cos(angle)

    stock = {
        datum.paper_id: (datum.x_um / 1000, datum.y_um / 1000)
        for datum in MOUNTS
        if datum.chassis_mount
    }
    assert set(stock) == {"3", "4", "7", "8"}
    for target, nominal in (((50, 0), 50), ((0, 50), 50)):
        assert math.dist(skew((0, 0)), skew(target)) == pytest.approx(nominal)
    for a, b, nominal in (("3", "4", 121.5), ("3", "7", 69)):
        assert math.dist(stock[a], stock[b]) == pytest.approx(nominal)
        assert math.dist(skew(stock[a]), skew(stock[b])) == pytest.approx(nominal)

    diagonals = [("3", "8"), ("4", "7")]
    assert [math.dist(stock[a], stock[b]) for a, b in diagonals] == pytest.approx(
        [139.725624, 139.725624], abs=1e-6
    )
    d1, d2 = (math.dist(skew(stock[a]), skew(stock[b])) for a, b in diagonals)
    assert (d1, d2) == pytest.approx((139.830304, 139.620865), abs=1e-6)
    assert 0.05 + 0.05 < abs(d1 - d2) < 0.15 + 0.15
