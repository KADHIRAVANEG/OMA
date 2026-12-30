# ruff: noqa: E501
# KiCad/SVG serialization records retain readable one-record-per-line formatting.
"""Original parametric OpenCascade engineering source; millimeters.
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Component solids are review envelopes, not supplier-certified models.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message_ProgressRange
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.RWGltf import RWGltf_CafWriter
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.StlAPI import StlAPI_Writer
from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
from OCP.TColStd import TColStd_IndexedDataMapOfStringString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_ColorGen, XCAFDoc_DocumentTool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from generate_prototype import body_box, physical_pads  # noqa: E402


def cylinder(x: float, y: float, z: float, radius: float, height: float):
    return BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), radius, height
    ).Shape()


def volume(shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def assembly(exploded: bool = False):
    design = json.loads((ROOT / "hardware/prototype/design.json").read_text())
    board_data = design["board"]
    board = BRepPrimAPI_MakeBox(
        board_data["width_mm"], board_data["height_mm"], board_data["thickness_mm"]
    ).Shape()
    for x, y in board_data["mounting_holes_mm"]:
        board = BRepAlgoAPI_Cut(
            board, cylinder(x, y, -1, board_data["mounting_drill_mm"] / 2, 4)
        ).Shape()
    shapes = {"PCB": (board, (0.1, 0.32, 0.26))}
    boxes = {}
    for part in design["parts"]:
        if part["kind"] in ("testpoint", "terminal2"):
            continue
        dx, dy, w, d, h = body_box(part["kind"])
        px, py = part["position_mm"]
        z = board_data["thickness_mm"] + (20 if exploded else 0)
        shape = BRepPrimAPI_MakeBox(gp_Pnt(px + dx, py + dy, z), w, d, h).Shape()
        color = (0.2, 0.3, 0.5) if part["ref"] == "RX1" else (0.45, 0.47, 0.48)
        shapes[part["ref"]] = (shape, color)
        boxes[part["ref"]] = [px + dx, py + dy, z, w, d, h]
    for i, (x, y) in enumerate(board_data["mounting_holes_mm"]):
        support = BRepAlgoAPI_Cut(cylinder(x, y, -6, 3, 6), cylinder(x, y, -7, 1.6, 8)).Shape()
        shapes[f"Support{i + 1}"] = (support, (0.7, 0.65, 0.45))
    return design, shapes, boxes


def export(exploded: bool = False) -> dict[str, object]:
    design, shapes, boxes = assembly(exploded)
    doc = TDocStd_Document(TCollection_ExtendedString("OMA"))
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    invalid = []
    for name, (shape, color) in shapes.items():
        if not BRepCheck_Analyzer(shape).IsValid():
            invalid.append(name)
        BRepMesh_IncrementalMesh(shape, 0.1)
        label = shape_tool.AddShape(shape, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        color_tool.SetColor(label, Quantity_Color(*color, Quantity_TOC_RGB), XCAFDoc_ColorGen)
    if invalid:
        raise RuntimeError(f"Invalid BRep solids: {invalid}")
    name = "prototype-exploded" if exploded else "prototype-assembly"
    step = STEPCAFControl_Writer()
    step.SetColorMode(True)
    step.SetNameMode(True)
    if not step.Transfer(doc, STEPControl_AsIs):
        raise RuntimeError("STEP transfer failed")
    if step.Write(str(ROOT / "cad/step" / f"{name}.step")) != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")
    # Input geometry is millimeters; glTF linear units are meters.
    XCAFDoc_DocumentTool.SetLengthUnit_s(doc, 0.001)
    gltf = RWGltf_CafWriter(
        TCollection_AsciiString(str(ROOT / "cad/assemblies" / f"{name}.glb")), True
    )
    if not gltf.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange()):
        raise RuntimeError("GLB write failed")
    if not exploded:
        if not StlAPI_Writer().Write(
            shapes["PCB"][0], str(ROOT / "cad/assemblies/prototype-board.stl")
        ):
            raise RuntimeError("STL write failed")
    clashes = []
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            common = BRepAlgoAPI_Common(shapes[a][0], shapes[b][0]).Shape()
            overlap = volume(common)
            if overlap > 1e-6:
                clashes.append({"a": a, "b": b, "overlap_mm3": overlap})
    # Probe/copper/lead attachment to PCB is intentional and excluded from body-vs-body test.
    report = {
        "status": "Analytically checked",
        "units": "mm",
        "solids": len(shapes),
        "all_brep_valid": not invalid,
        "body_interferences": clashes,
        "port_access": "Both optical module envelopes extend past Y=50 board edge; reserve 25 mm clear approach and separate cable bend space, subject to cable datasheet review",
        "limitations": "Body envelopes and M3 support geometry are review tools, not vendor-certified part tolerances; no connector latch or optical alignment sign-off",
        "body_boxes": boxes,
    }
    return report


def drawing() -> None:
    design, _, boxes = assembly()
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="850" viewBox="-8 -10 112 85">',
        '<rect x="0" y="0" width="80" height="50" fill="#edf3ef" stroke="black" stroke-width=".2"/>',
        '<g font-family="sans-serif" font-size="1.7">',
    ]
    for x, y in design["board"]["mounting_holes_mm"]:
        svg.append(
            f'<circle cx="{x}" cy="{y}" r="1.6" fill="white" stroke="black" stroke-width=".2"/>'
        )
    for name, (x, y, _, w, h, _) in boxes.items():
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#354e59" stroke-width=".15"/><text x="{x}" y="{y - 1}">{name}</text>'
        )
    for part in design["parts"]:
        x, y = part["position_mm"]
        for _number, (dx, dy) in physical_pads(part["kind"]).items():
            svg.append(f'<circle cx="{x + dx}" cy="{y + dy}" r=".45" fill="#9b7a3c"/>')
    svg += [
        '<text x="0" y="62">OMA Target A A0 - 80 × 50 × 1.6 mm; holes Ø3.2 at (3,3),(77,3),(3,47),(77,47)</text>',
        '<text x="0" y="67">© 2026 Kadhiravan EG. All Rights Reserved. DESIGN REVIEW ONLY - NOT FOR FABRICATION</text>',
        '<text x="0" y="72">Top view / PCB coordinates. Part bodies are clearance envelopes; supplier fit review outstanding.</text></g></svg>',
    ]
    (ROOT / "cad/drawings/prototype-top.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    result = export()
    export(True)
    drawing()
    (ROOT / "docs/verification/mechanical.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "body_boxes"}, indent=2))
    if result["body_interferences"]:
        raise SystemExit("Body envelope interference requires correction")
