"""Original 1:1 CM5IO rev 2 envelope fit plate. Not a PCB or schematic."""

import math
import sys
from pathlib import Path

import bpy

SIZE = (160.0, 90.0, 1.6)  # mm; one Blender unit exports as one STL mm.
RADIUS = 3.5
HOLE_DIAMETER_MM = 2.7
# Vendor KiCad board frame translated from (79, 70) and Y flipped.
BOARD_HOLES = (
    (11, 8),
    (3.5, 3.5),
    (3.5, 52.5),
    (61.5, 3.5),
    (61.5, 52.5),
    (132.5, 77),
    (11, 77),
    (132.5, 8),
)


def plate():
    w, h, t = SIZE
    outline = [
        (
            x + RADIUS * math.cos(math.radians(a + step * 7.5)),
            y + RADIUS * math.sin(math.radians(a + step * 7.5)),
        )
        for x, y, a in [
            (w - RADIUS, RADIUS, -90),
            (w - RADIUS, h - RADIUS, 0),
            (RADIUS, h - RADIUS, 90),
            (RADIUS, RADIUS, 180),
        ]
        for step in range(13)
    ]
    n = len(outline)
    vertices = [(x, y, z) for z in (0, t) for x, y in outline]
    faces = [
        tuple(reversed(range(n))),
        tuple(range(n, 2 * n)),
        *((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)),
    ]
    mesh = bpy.data.meshes.new("R2 envelope")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("OMA CM5 fit plate — NO COPPER", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    for x, y in BOARD_HOLES:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48,
            radius=HOLE_DIAMETER_MM / 2,
            depth=t + 4,
            location=(x, y, t / 2),
        )
        tool = bpy.context.object
        bpy.context.view_layer.objects.active = obj
        m = obj.modifiers.new("Nominal mounting clearance", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", tool
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(tool, do_unlink=True)
    obj["notice"] = "Mechanical fit gauge only; no circuitry, thermals or connector geometry."
    return obj


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.001
    obj = plate()
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "oma-cm5io-r2-fit.blend"), compress=True)
    bpy.ops.wm.stl_export(
        filepath=str(output / "oma-cm5io-r2-fit.stl"),
        export_selected_objects=True,
        global_scale=1,
        use_scene_unit=False,
    )


if __name__ == "__main__":
    main()
