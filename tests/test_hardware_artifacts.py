"""Check release gates and native artifact correspondence; no physical claims."""

import json
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_native_kicad_reports_and_release_gate():
    erc = json.loads((ROOT / "docs/verification/erc.json").read_text())
    assert all(not sheet["violations"] for sheet in erc["sheets"])
    drc = json.loads((ROOT / "docs/verification/drc.json").read_text())
    assert not drc["violations"]
    assert not drc["unconnected_items"]
    assert not drc["schematic_parity"]
    budget = json.loads((ROOT / "photonics/link-budget/prototype-budget.json").read_text())
    assert budget["optical_reference_budget"]["window_closed"] is False
    assert budget["release_blockers"]


def test_exported_schematic_nets_match_the_design_register():
    design = json.loads((ROOT / "hardware/prototype/design.json").read_text())
    expected = {
        (p["ref"], number): net
        for p in design["parts"]
        for number, net in p["pins"].items()
        if net is not None
    }
    schematic = ET.parse(ROOT / "docs/verification/prototype.net.xml")
    actual = {}
    for net in schematic.findall(".//nets/net"):
        name = net.attrib["name"].lstrip("/")
        if name.startswith("unconnected-"):
            continue
        for node in net.findall("node"):
            ref = node.attrib["ref"]
            if not ref.startswith("#"):
                actual[(ref, node.attrib["pin"])] = name
    assert actual == expected


def test_mechanical_artifacts_are_real_and_review_limited():
    report = json.loads((ROOT / "docs/verification/mechanical.json").read_text())
    assert report["all_brep_valid"]
    assert not report["body_interferences"]
    assert report["limitations"]
    for name in ("prototype-assembly", "prototype-exploded"):
        step = (ROOT / "cad/step" / f"{name}.step").read_text()
        assert step.startswith("ISO-10303-21;") and "MANIFOLD_SOLID_BREP" in step
        glb = (ROOT / "cad/assemblies" / f"{name}.glb").read_bytes()
        assert glb[:4] == b"glTF" and struct.unpack_from("<I", glb, 4)[0] == 2
        json_size = struct.unpack_from("<I", glb, 12)[0]
        scene = json.loads(glb[20 : 20 + json_size])
        assert len(scene["meshes"]) >= 20
    assert not list((ROOT / "hardware/prototype/fabrication").glob("*.gbr"))


def test_design_evidence_is_not_stale():
    import hashlib

    record = json.loads((ROOT / "docs/verification/artifact-evidence.json").read_text())
    assert record["hardware_validation"] == "Not available"
    for name, digest in record["inputs_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
