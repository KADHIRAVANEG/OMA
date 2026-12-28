"""Keep the public research entry points linked to real repository artifacts."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEXES = (
    ROOT / "docs/README.md",
    ROOT / "docs/research/README.md",
    ROOT / "docs/mechanical/README.md",
)


def test_research_entry_points_exist():
    for index in INDEXES:
        content = index.read_text(encoding="utf-8")
        assert content.isascii()
        links = re.findall(r"\]\(([^)]+)\)", content)
        assert links
        for link in links:
            # External primary-source citations are not repository entry
            # points; CI verifies local paths and anchors, not live sites.
            if link.startswith(("https://", "http://")):
                continue
            relative, _, anchor = link.partition("#")
            target = (index.parent / relative).resolve()
            assert target.is_relative_to(ROOT), link
            assert target.is_file(), f"{index.name}: {relative}"
            if anchor:
                headings = (
                    re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
                    for heading in re.findall(
                        r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.MULTILINE
                    )
                )
                assert anchor in headings, link


def test_root_readme_exposes_documentation_index():
    root_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "](docs/README.md)" in root_readme
