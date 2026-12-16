"""Guard reproducible drawings and prevent accidental external SVG dependencies."""

import runpy
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_board_drawings_match_generator_and_are_self_contained():
    generate = runpy.run_path(str(ROOT / "visualization/scripts/build_board_blueprints.py"))[
        "generate"
    ]
    for name, isometric in [("top", False), ("isometric", True)]:
        path = ROOT / f"visualization/public/blueprints/oma-pi-board-{name}.svg"
        assert path.read_text() == generate(isometric)
        drawing = ET.fromstring(path.read_text())
        assert drawing.attrib["viewBox"] == "0 0 1400 800"
        for element in drawing.iter():
            assert not element.tag.endswith("script")
            for attribute, value in element.attrib.items():
                if attribute.endswith("href"):
                    assert value.startswith("#")
