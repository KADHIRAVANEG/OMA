"""Read back the committed ReportLab blueprint's true-size vector coordinates.

This is deliberately a check of this simple two-page artifact, not a
general PDF interpreter or a claim about a physical printer.
"""

import base64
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
    objects = dict(re.findall(rb"(?ms)^(\d+) 0 obj\n(.*?)^endobj$", blob))
    pages = [obj for obj in objects.values() if re.search(rb"/Type /Page\b", obj)]
    assert len(pages) == 2
    assert all(b"/UserUnit" not in page and b"/CropBox" not in page for page in pages)
    assert all(b"/Rotate 0" in page for page in pages)
    # Resolve page one through the declared page tree, rather than picking
    # the first arbitrary compressed stream from the document.
    tree = next(obj for obj in objects.values() if b"/Type /Pages" in obj)
    first = re.search(rb"/Kids \[ (\d+) 0 R \d+ 0 R \]", tree)
    assert first is not None
    page = objects[first[1]]
    media = re.search(rb"/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]", page)
    assert media is not None
    assert [float(v) * POINT_TO_MM for v in media.groups()] == pytest.approx([297, 210], abs=TOL_MM)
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
