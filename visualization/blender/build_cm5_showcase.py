"""Original OMA representation on a CM5IO size envelope; not manufacturing CAD."""

import sys
from pathlib import Path

import bpy


def material(name, rgb, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    return m


def box(name, xyz, size, finish, bevel=0.45):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    edge = o.modifiers.new("Illustration bevel", "BEVEL")
    edge.width = bevel
    edge.segments = 3
    bpy.ops.object.modifier_apply(modifier=edge.name)
    o.data.materials.append(finish)
    return o


def main():
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    plate = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    plate.name = "Nominal 160 × 90 mm CM5IO reference envelope"
    board = material("Carrier board – blue", (0.028, 0.11, 0.17))
    compute = material("CM5 module – green", (0.03, 0.38, 0.24))
    metal = material("Illustrative connector shells", (0.45, 0.56, 0.64), 0.52)
    dark = material("Electronic packages", (0.038, 0.052, 0.07))
    copper = material("Electrical support paths – amber", (0.75, 0.34, 0.08), 0.32)
    optical = material("Proposed optical path – cyan", (0.035, 0.71, 0.95))
    plate.data.materials.append(board)
    box(
        "CM5 nominal 55 × 40 mm outline; placement schematic",
        (105, 54, 6),
        (55, 40, 1.5),
        compute,
    )
    box("Compute package", (103, 57, 8), (19, 17, 3), dark)
    box("Local memory remains electrical", (123, 61, 8), (11, 9, 2.8), dark)
    box("Boot storage remains electrical", (117, 41, 8), (12, 9, 2.5), dark)
    for x in (84, 126):
        box(
            "Module electrical connector — illustrative",
            (x, 54, 3),
            (4, 26, 2),
            dark,
            0.3,
        )
    box(
        "Copper management connector — not a chosen footprint",
        (29, 8, 8),
        (16, 13, 12),
        metal,
    )
    box("Power input region — not a chosen footprint", (51, 7, 4), (12, 9, 4), metal)
    box(
        "Optical daughterboard reservation — not a chosen footprint",
        (33, 55, 5),
        (39, 25, 1.6),
        board,
    )
    box("Electro-optical bridge placeholder", (39, 53, 8), (15, 12, 4), dark)
    box("Optical outlet envelope placeholder", (13, 55, 9), (17, 15, 10), metal)
    for y in (52, 57):
        box("Conceptual optical pair", (25, y, 8), (20, 1.4, 1.1), optical, 0.3)
    for y in (46, 49, 63):
        box("Conceptual electrical host path", (64, y, 2), (40, 0.85, 0.3), copper, 0.1)
    for x in (44, 48, 52):
        box("Illustrative retained power path", (x, 26, 2), (1.15, 24, 0.3), copper, 0.1)
    for o in bpy.context.scene.objects:
        o.select_set(o.type == "MESH")
    bpy.context.scene["notice"] = (
        "Only the outer plate is nominal reference-fit geometry. "
        "Module and port placement is proposed; not a PCB design."
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "oma-cm5-carrier-showcase.blend"), compress=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out / "oma-cm5-carrier.glb"),
        export_format="GLB",
        use_selection=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )


if __name__ == "__main__":
    main()
