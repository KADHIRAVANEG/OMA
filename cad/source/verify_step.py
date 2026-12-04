"""Read back exported STEP; check independently that all solids survive interchange."""

from pathlib import Path

from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

root = Path(__file__).resolve().parents[2]
for name in ("prototype-assembly", "prototype-exploded"):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(root / "cad/step" / f"{name}.step")) == IFSelect_RetDone
    assert reader.TransferRoots() > 0
    shape = reader.OneShape()
    assert BRepCheck_Analyzer(shape).IsValid()
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    count = 0
    while explorer.More():
        count += 1
        explorer.Next()
    assert count == 20, (name, count)
    print(f"PASS: {name} STEP readback valid with {count} solids")
