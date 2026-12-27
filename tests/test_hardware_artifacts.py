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
    # A self-proclaimed pass contradicting the unchanged reference parameters
    # cannot be summarized, even in a freshly generated evidence record.
    with pytest.raises(ValueError, match="Optical reference replay mismatch"):
        summarize(tmp_path)

    from oma.engineering import report

    design_path = tmp_path / module["INPUTS"][0]
    design = json.loads(design_path.read_text())
    design["optical"]["assumed_extra_loss_db"] = 3.5
    design_path.write_text(json.dumps(design))
    budget = report(design)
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


def test_native_summary_refuses_ambiguous_or_incomplete_scope(tmp_path):
    import runpy
    import shutil

    import pytest

    module = runpy.run_path(str(ROOT / "tools/record_hardware_evidence.py"))
    for name in module["INPUTS"] + module["REPORTS"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    summarize = module["summarize"]
    original = summarize(tmp_path)
    assert original["design_rule_checks"]["status"] == "PASS"

    for kind, name in zip(("erc", "drc"), module["NATIVE_ANALYTICAL_REPORTS"][:2], strict=True):
        path = tmp_path / name
        content = path.read_text()
        for severities in ([], ["warning"], ["error"], ["error", "warning", "error"], None):
            data = json.loads(content)
            data["included_severities"] = severities
            path.write_text(json.dumps(data))
            with pytest.raises(ValueError, match="must include error and warning"):
                summarize(tmp_path)
        for field in ("$schema", "source"):
            data = json.loads(content)
            data[field] = "wrong"
            path.write_text(json.dumps(data))
            with pytest.raises(ValueError, match=f"Unexpected {kind.upper()}"):
                summarize(tmp_path)
        # Contradictory repeated finding fields (nested for ERC) must not
        # silently resolve to the last empty list.
        duplicate = content.replace(
            '"violations": []', '"violations": [{"type": "synthetic"}], "violations": []'
        )
        assert duplicate != content
        path.write_text(duplicate)
        with pytest.raises(ValueError, match="Duplicate report field: violations"):
            summarize(tmp_path)
        path.write_text(content)

    budget_path = tmp_path / module["NATIVE_ANALYTICAL_REPORTS"][2]
    budget = budget_path.read_text()
    duplicate = budget.replace(
        '"window_closed": false', '"window_closed": true, "window_closed": false'
    )
    assert duplicate != budget
    budget_path.write_text(duplicate)
    with pytest.raises(ValueError, match="Duplicate report field: window_closed"):
        summarize(tmp_path)
    budget_path.write_text(budget.replace('"window_closed": false', '"window_closed": NaN'))
    with pytest.raises(ValueError, match="Nonfinite report constant"):
        summarize(tmp_path)
    budget_path.write_text(budget)
    assert summarize(tmp_path) == original


def test_verify_refuses_duplicate_saved_manifest(tmp_path):
    import runpy
    import shutil
    import subprocess
    import sys

    tool = "tools/record_hardware_evidence.py"
    module = runpy.run_path(str(ROOT / tool))
    for name in module["INPUTS"] + module["REPORTS"] + [module["RECORD"], tool]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    command = [sys.executable, str(tmp_path / tool), "--verify"]
    subprocess.run(command, check=True)
    manifest = tmp_path / module["RECORD"]
    original = manifest.read_text()
    mutated = original.replace(
        '"hardware_validation": "Not available"',
        '"hardware_validation": "synthetic claimed pass", "hardware_validation": "Not available"',
    )
    assert mutated != original
    manifest.write_text(mutated)
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0
    assert "Duplicate report field: hardware_validation" in result.stderr
    assert manifest.read_text() == mutated


def test_optical_reference_replay_rejects_wrong_derived_fields(tmp_path):
    import runpy
    import shutil

    import pytest

    from oma.engineering import report

    module = runpy.run_path(str(ROOT / "tools/record_hardware_evidence.py"))
    for name in module["INPUTS"] + module["REPORTS"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    summarize = module["summarize"]
    budget_path = tmp_path / module["REPORTS"][2]
    original = budget_path.read_text()
    for section, key, bad in (
        ("optical_reference_budget", "overload_reserve_db", 2.4),
        ("optical_reference_budget", "received_min_dbm", True),
        ("optical_reference_budget", "window_closed", 0),
        ("optical_reference_loss_window", "min_total_added_loss_db", 0),
        ("optical_reference_loss_window", "assumed_added_loss_meets_window", True),
        ("optical_reference_loss_window", "nonnegative_window_exists", 1),
    ):
        budget = json.loads(original)
        budget[section][key] = bad
        budget_path.write_text(json.dumps(budget))
        with pytest.raises(ValueError, match="Optical reference replay mismatch"):
            summarize(tmp_path)
    # Changing the registered assumption without regenerating the optical
    # calculations is also rejected, including close-to-boundary cases.
    budget_path.write_text(original)
    design_path = tmp_path / module["INPUTS"][0]
    design = json.loads(design_path.read_text())
    for loss, closed in ((2.899999999, False), (2.9, True), (4.1, True), (4.100000001, False)):
        design["optical"]["assumed_extra_loss_db"] = loss
        design_path.write_text(json.dumps(design))
        budget = report(design)
        budget_path.write_text(json.dumps(budget))
        result = summarize(tmp_path)
        assert result["requirement_closure"]["reference_optical_window_A05"] == (
            "PASS" if closed else "FAIL"
        )
        assert result["requirement_closure"]["status"] == "BLOCKED"
        assert result["fabrication_release"] == "NOT RELEASED"
    budget_path.write_text(original)
    with pytest.raises(ValueError, match="Optical reference replay mismatch"):
        summarize(tmp_path)
