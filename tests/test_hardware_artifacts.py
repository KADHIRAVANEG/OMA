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


def test_summary_is_consistent_and_separates_verdicts():
    import subprocess
    import sys

    record = json.loads((ROOT / "docs/verification/artifact-evidence.json").read_text())
    assert record["tool_execution"]["status"] == "Recorded reports present"
    assert record["design_rule_checks"]["status"] == "PASS"
    assert record["requirement_closure"]["status"] == "BLOCKED"
    assert record["requirement_closure"]["reference_optical_window_A05"] == "FAIL"
    assert record["hardware_validation"] == "Not available"
    assert record["fabrication_release"] == "NOT RELEASED"
    assert "status" not in record
    subprocess.run(
        [sys.executable, str(ROOT / "tools/record_hardware_evidence.py"), "--verify"],
        check=True,
    )


def test_summary_never_promotes_a_rule_or_optical_pass_to_hardware_release(tmp_path):
    import runpy
    import shutil

    import pytest

    module = runpy.run_path(str(ROOT / "tools/record_hardware_evidence.py"))
    for name in module["INPUTS"] + module["REPORTS"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    summarize = module["summarize"]
    drc_path = tmp_path / module["REPORTS"][1]
    drc = json.loads(drc_path.read_text())
    drc["violations"] = [{"type": "synthetic verification fixture"}]
    drc_path.write_text(json.dumps(drc))
    result = summarize(tmp_path)
    assert result["design_rule_checks"]["status"] == "FAIL"
    assert result["design_rule_checks"]["finding_counts"]["drc"] == 1
    assert result["requirement_closure"]["reference_optical_window_A05"] == "FAIL"

    budget_path = tmp_path / module["REPORTS"][2]
    budget = json.loads(budget_path.read_text())
    budget["optical_reference_budget"]["window_closed"] = True
    budget["release_blockers"] = []
    budget_path.write_text(json.dumps(budget))
    result = summarize(tmp_path)
    assert result["requirement_closure"]["reference_optical_window_A05"] == "PASS"
    assert result["requirement_closure"]["status"] == "BLOCKED"
    assert result["fabrication_release"] == "NOT RELEASED"
    assert result["hardware_validation"] == "Not available"

    del drc["schematic_parity"]
    drc_path.write_text(json.dumps(drc))
    with pytest.raises(KeyError):
        summarize(tmp_path)
