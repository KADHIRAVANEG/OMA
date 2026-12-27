"""Blender print-only CM5 clearance coupon; millimetres, no functional PCB."""

import sys
from pathlib import Path

import bpy

SIZE_MM = (44.0, 12.0, 1.6)
# Preserve the full gauge's 48-segment nominal hole representation.
CIRCULAR_SEGMENTS = 48
HOLES_MM = ((6, 6, 2.7), (16, 6, 2.8), (26, 6, 2.9), (36, 6, 3.0))


def coupon():
    w, h, thickness = SIZE_MM
    bpy.ops.mesh.primitive_cube_add(size=1, location=(w / 2, h / 2, thickness / 2))
    plate = bpy.context.object
    plate.name = "OMA clearance coupon - print only"
    plate.scale = SIZE_MM
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for x, y, diameter in HOLES_MM:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=CIRCULAR_SEGMENTS,
            radius=diameter / 2,
            depth=thickness + 4,
            location=(x, y, thickness / 2),
        )
        tool = bpy.context.object
        bpy.context.view_layer.objects.active = plate
        cut = plate.modifiers.new("Local through-hole clearance", "BOOLEAN")
        cut.operation, cut.solver, cut.object = "DIFFERENCE", "EXACT", tool
        bpy.ops.object.modifier_apply(modifier=cut.name)
        bpy.data.objects.remove(tool, do_unlink=True)
    plate["notice"] = "Print-only coupon; no PCB, full-board scale or physical qualification."
    plate["reading_direction"] = "Read from the 6 mm end toward the 8 mm end."
    return plate


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.001
    plate = coupon()
    plate.select_set(True)
    bpy.context.view_layer.objects.active = plate
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "oma-cm5-hole-coupon.blend"), compress=True)
    bpy.ops.wm.stl_export(
        filepath=str(output / "oma-cm5-hole-coupon.stl"),
        export_selected_objects=True,
        global_scale=1,
        use_scene_unit=False,
    )


if __name__ == "__main__":
    main()
