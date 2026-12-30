"""Read back the engineering GLB writer's bounded, flat CAD scene profile."""

import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def expected_bounds(exploded):
    board = json.loads((ROOT / "hardware/prototype/design.json").read_text())["board"]
    mechanical = json.loads((ROOT / "docs/verification/mechanical.json").read_text())
    expected = {"PCB": (0, 0, 0, board["width_mm"], board["height_mm"], board["thickness_mm"])}
    for ref, (x, y, z, w, d, h) in mechanical["body_boxes"].items():
        z += 20 if exploded else 0
        expected[ref] = (x, y, z, x + w, y + d, z + h)
    for i, (x, y) in enumerate(board["mounting_holes_mm"], 1):
        expected[f"Support{i}"] = (x - 3, y - 3, -6, x + 3, y + 3, 0)
    return expected


def read_bounds(path):
    raw = path.read_bytes()
    if struct.unpack_from("<4sII", raw) != (b"glTF", 2, len(raw)):
        raise ValueError("Wrong GLB header")
    size, kind = struct.unpack_from("<I4s", raw, 12)
    if kind != b"JSON":
        raise ValueError("Missing GLB JSON")
    scene = json.loads(raw[20 : 20 + size])
    bin_start = 20 + size
    data_size, kind = struct.unpack_from("<I4s", raw, bin_start)
    data = raw[bin_start + 8 :]
    if kind != b"BIN\x00" or len(data) != data_size:
        raise ValueError("Wrong GLB binary chunk")
    roots = scene["scenes"][scene.get("scene", 0)]["nodes"]
    nodes = scene["nodes"]
    if sorted(roots) != list(range(len(nodes))):
        raise ValueError("Expected one flat scene containing every CAD node")
    bounds = {}
    for node in nodes:
        # Do not accidentally accept bounds in local space when the scene has
        # a transform, hierarchy, or other layout beyond this writer profile.
        if set(node) != {"mesh", "name"} or node["name"] in bounds:
            raise ValueError("Unexpected CAD node profile")
        points = []
        for primitive in scene["meshes"][node["mesh"]]["primitives"]:
            acc = scene["accessors"][primitive["attributes"]["POSITION"]]
            view = scene["bufferViews"][acc["bufferView"]]
            if (
                acc["type"] != "VEC3"
                or acc["componentType"] != 5126
                or acc.get("normalized", False)
                or "sparse" in acc
                or view["buffer"] != 0
            ):
                raise ValueError("Expected dense float32 positions in embedded buffer")
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = view.get("byteStride", 12)
            count = acc["count"]
            end = start + (count - 1) * stride + 12
            if (
                stride < 12
                or count <= 0
                or start < view.get("byteOffset", 0)
                or end > view.get("byteOffset", 0) + view["byteLength"]
                or end > len(data)
            ):
                raise ValueError("Position accessor exceeds binary view")
            values = [struct.unpack_from("<fff", data, start + i * stride) for i in range(count)]
            if not all(math.isfinite(v) for point in values for v in point):
                raise ValueError("Nonfinite position")
            points.extend(values)
        if not points:
            raise ValueError("CAD mesh has no position data")
        bounds[node["name"]] = tuple(
            1000 * f(p[axis] for p in points) for f in (min, max) for axis in range(3)
        )
    return bounds


def verify(path, exploded):
    expected, actual = expected_bounds(exploded), read_bounds(path)
    if set(actual) != set(expected) or len(expected) != 20:
        raise ValueError("Unexpected engineering mesh roster")
    for ref, target in expected.items():
        # The round standoffs are tessellated with 0.1 mm deflection.
        # Box faces need only float32 numerical tolerance.
        tolerance = 0.1 if ref.startswith("Support") else 0.001
        if not all(
            math.isclose(a, b, rel_tol=0, abs_tol=tolerance)
            for a, b in zip(actual[ref], target, strict=True)
        ):
            raise ValueError(f"{path.name}: {ref} bounds {actual[ref]} != {target} mm")
    print(f"PASS: {path.name}: 20 named meshes, meter-to-mm binary position bounds")


if __name__ == "__main__":
    for name, exploded in (("prototype-assembly", False), ("prototype-exploded", True)):
        verify(ROOT / "cad/assemblies" / f"{name}.glb", exploded)
