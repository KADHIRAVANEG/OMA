"""Generate OMA conceptual figures in Blender 4.3+.

Run: blender -b -t 6 -P build_oma_figures.py -- --out ./output
Copyright © 2026 Kadhiravan EG. All Rights Reserved.
Illustrative geometry, not fabrication data or simulation results.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

PALETTE = {
    "pcb": (0.025, 0.105, 0.12),
    "lightpcb": (0.057, 0.19, 0.22),
    "floor": (0.016, 0.023, 0.041),
    "body": (0.08, 0.12, 0.18),
    "metal": (0.27, 0.37, 0.47),
    "silk": (0.68, 0.83, 0.88),
    "silver": (0.81, 0.86, 0.91),
    "power": (0.66, 0.243, 0.061),
    "copper": (0.88, 0.39, 0.12),
    "optic": (0.025, 0.71, 0.92),
    "optic_dim": (0.033, 0.255, 0.36),
    "secondary": (0.08, 0.173, 0.27),
    "mint": (0.083, 0.405, 0.39),
    "grid": (0.17, 0.35, 0.40),
    "text": (0.78, 0.90, 0.97),
    "sub": (0.36, 0.56, 0.71),
}
MATS = {}
COLS = {}


def mat(name, metallic=0.0, glow=0.0):
    key = name, metallic, glow
    if key not in MATS:
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*PALETTE[name], 1)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*PALETTE[name], 1)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = 0.41
        if glow:
            bsdf.inputs["Emission Color"].default_value = (*PALETTE[name], 1)
            bsdf.inputs["Emission Strength"].default_value = glow
        MATS[key] = m
    return MATS[key]


def place(o, col):
    if col not in COLS:
        c = bpy.data.collections.new(col)
        bpy.context.scene.collection.children.link(c)
        COLS[col] = c
    for c in list(o.users_collection):
        c.objects.unlink(o)
    COLS[col].objects.link(o)
    return o


def cub(name, p, size, color, bevel=0.05, col="Hardware", metallic=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("Rounded edges", "BEVEL")
        mod.width, mod.segments = bevel, 2
        normal = o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    o.data.materials.append(mat(color, metallic))
    return place(o, col)


def cyl(name, p, r, depth, color, col="Hardware", metallic=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r, depth=depth, location=p)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat(color, metallic))
    return place(o, col)


def line(name, pts, color, radius=0.025, glow=0.0, col="Signal paths", smooth=False):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.resolution_u, c.bevel_resolution, c.bevel_depth = 12, 3, radius
    spl = c.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        spl.bezier_points.add(len(pts) - 1)
        for v, p in zip(spl.bezier_points, pts, strict=True):
            v.co = p
            v.handle_left_type = v.handle_right_type = "AUTO"
    else:
        spl.points.add(len(pts) - 1)
        for v, p in zip(spl.points, pts, strict=True):
            v.co = (*p, 1)
    o = bpy.data.objects.new(name, c)
    c.materials.append(mat(color, glow=glow))
    return place(o, col)


def text_obj(name, words, size, color, align="LEFT"):
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.size, c.align_x = words, size, align
    c.space_character = 1.08
    c.materials.append(mat(color, glow=0.87))
    return place(bpy.data.objects.new(name, c), "Editorial annotations")


def overlay(cam, name, words, xy, size, color, align="LEFT"):
    o = text_obj(name, words, size, color, align)
    o.parent, o.location = cam, (*xy, -2)
    return o


def panel(cam, name, x, y, w, h, color):
    o = cub(name, (0, 0, 0), (w, h, 0.012), color, 0.01, "Editorial annotations")
    o.data.materials.clear()
    o.data.materials.append(mat(color, glow=0.42))
    o.parent, o.location = cam, (x + w / 2, y + h / 2, -2.03)
    o.visible_shadow = False
    return o


def tag(cam, name, pt, words, side="LEFT"):
    q = cam.matrix_world.inverted() @ Vector(pt)
    o = overlay(cam, name, words, (q.x, q.y), 0.146, "text", side)
    return o


def package(name, x, y, z, w, h, main="metal", fins=False):
    col = "Electronic endpoints"
    cub(name + " substrate", (x, y, z + 0.10), (w, h, 0.21), "body", 0.09, col)
    cub(name + " outer lid", (x, y, z + 0.26), (w - 0.22, h - 0.22, 0.17), main, 0.10, col, 0.3)
    cub(
        name + " inset die",
        (x, y, z + 0.38),
        (w * 0.57, h * 0.57, 0.13),
        "secondary",
        0.08,
        col,
        0.32,
    )
    for i in range(5):
        cub(
            name + " contact",
            (x - w * 0.38 + i * w * 0.19, y - h / 2 - 0.02, z + 0.08),
            (0.12, 0.14, 0.10),
            "power",
            0.02,
            col,
            0.5,
        )
    if fins:
        for i in range(8):
            cub(
                name + " cooling fin",
                (x - w * 0.36 + i * w * 0.103, y, z + 0.48),
                (0.11, h * 0.63, 0.17),
                "metal",
                0.035,
                col,
                0.35,
            )


def eoi(name, x, y, z, w=0.59, h=0.71):
    col = "Electro-optical interfaces"
    cub(name + " package", (x, y, z + 0.09), (w, h, 0.20), "body", 0.055, col)
    cub(name + " top plate", (x, y, z + 0.20), (w - 0.12, h - 0.12, 0.07), "mint", 0.033, col, 0.27)
    for dx in (-0.135, 0.135):
        cyl(name + " coupler", (x + dx, y, z + 0.26), 0.061, 0.049, "optic", col)
    for dy in (-0.22, 0, 0.22):
        cub(
            name + " contact",
            (x - w * 0.53, y + dy, z + 0.06),
            (0.14, 0.11, 0.05),
            "copper",
            0.015,
            col,
        )


def area(name, xyz, target, energy, size, color):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.shape, light.size, light.color = energy, "DISK", size, color
    o = bpy.data.objects.new(name, light)
    o.location = xyz
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    place(o, "Studio")


def configure(name, camera_pos, target, scale):
    global COLS
    COLS = {}
    s = bpy.data.scenes.new(name)
    bpy.context.window.scene = s
    s.render.engine = "CYCLES"
    s.cycles.samples = 40
    s.cycles.use_denoising = False
    s.render.resolution_x, s.render.resolution_y = 1600, 1080
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.film_transparent = False
    s.world = bpy.data.worlds.new(name + " studio")
    s.world.use_nodes = True
    world = s.world.node_tree.nodes.get("Background")
    world.inputs[0].default_value = (0.094, 0.14, 0.22, 1)
    world.inputs[1].default_value = 0.32
    s.view_settings.view_transform = "AgX"
    c = bpy.data.cameras.new(name + " camera")
    c.type, c.ortho_scale = "ORTHO", scale
    c.clip_end = 300
    cam = bpy.data.objects.new(name + " camera", c)
    place(cam, "Studio")
    cam.location = camera_pos
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    bpy.context.view_layer.update()
    area("Warm key", (2, -3, 9), (0, 0, 0), 1250, 8, (1, 0.82, 0.72))
    area("Cool fill", (-7, 5, 7), (0, 0, 0), 1400, 7, (0.48, 0.76, 1))
    area("Rim", (5, 6, 4), (0, 0, 0), 930, 6, (0.40, 0.65, 1))
    cub("Studio stage", (0, 0, -0.39), (90, 90, 0.12), "floor", 0, "Studio")
    return s, cam


def legend(cam, scale):
    left = -scale * 0.455
    base = -scale * 0.291
    panel(cam, "Optical color swatch", left, base + 0.006, 0.16, 0.047, "optic")
    overlay(cam, "Optical key", "Optical payload", (left + 0.25, base), 0.145, "text")
    panel(cam, "Electrical color swatch", left + 1.92, base + 0.006, 0.16, 0.047, "copper")
    overlay(cam, "Electrical key", "Electrical / power", (left + 2.17, base), 0.145, "text")
    overlay(
        cam, "Status", "CONCEPTUAL  /  NOT TO SCALE", (scale * 0.455, base), 0.136, "sub", "RIGHT"
    )


def explode():
    s, cam = configure("01 Exploded system architecture", (8, -11, 11), (0.02, 0.05, 1.21), 15.05)
    xw, yw = 6.64, 8.0
    # Stack separates the functions conceptually, not actual PCB build-up.
    cub("Electrical carrier", (0, 0, 0.04), (xw, yw, 0.18), "pcb", 0.16, "Electrical support plane")
    cub(
        "Electrical carrier trim",
        (0, 0, 0.155),
        (6.48, 7.85, 0.04),
        "lightpcb",
        0.1,
        "Electrical support plane",
    )
    for i in range(10):
        d = (i - 4.5) * 0.105
        line(
            "Electrical power/control trunk",
            [
                (-3.02, -3.47 + d, 0.19),
                (-2.69, -3.14 + d, 0.19),
                (-2.69, 2.67 + d, 0.19),
                (-1.9, 3.40 + d, 0.19),
                (2.75, 3.40 + d, 0.19),
            ],
            "power" if i % 3 else "copper",
            0.025,
            0,
            "Electrical support plane",
        )
        line(
            "Electrical endpoint fanout",
            [
                (-2.67, -1.95 + d, 0.19),
                (-1.91, -1.19 + d, 0.19),
                (0.26, -1.19 + d, 0.19),
                (1.2, -0.24 + d, 0.19),
                (2.92, -0.24 + d, 0.19),
            ],
            "copper",
            0.017,
            0,
            "Electrical support plane",
        )
    rail = (-2.85, 2.85)
    edge = (-3.58, 3.58)
    for x in rail:
        for y in edge:
            cyl(
                "Electrical frame mounting reference",
                (x, y, 0.18),
                0.15,
                0.095,
                "metal",
                "Electrical support plane",
                0.65,
            )
            cyl(
                "Electrical frame reference center",
                (x, y, 0.236),
                0.073,
                0.025,
                "body",
                "Electrical support plane",
            )
            line(
                "Exploded assembly registration",
                [(x, y, 0.26), (x, y, 2.68)],
                "grid",
                0.013,
                0,
                "Exploded registration",
            )
    # Outline-only optical layer intentionally keeps the channels readable.
    for x in (-3.26, 3.26):
        cub(
            "Photonic routing plane edge",
            (x, 0, 1.53),
            (0.16, 7.89, 0.12),
            "lightpcb",
            0.055,
            "Photonic routing plane",
        )
    for y in (-3.87, 3.87):
        cub(
            "Photonic routing plane edge",
            (0, y, 1.53),
            (6.64, 0.16, 0.12),
            "lightpcb",
            0.055,
            "Photonic routing plane",
        )
    for dy in (-0.082, 0.082):
        line(
            "Proposed processor-accelerator optical route",
            [
                (0.02, -1.39 + dy, 1.63),
                (0.59, -1.39 + dy, 1.63),
                (0.83, -1.15 + dy, 1.63),
                (0.83, 0.72 + dy, 1.63),
                (0.59, 0.96 + dy, 1.63),
                (0.02, 0.96 + dy, 1.63),
            ],
            "optic",
            0.045,
            1.45,
            "Photonic routing plane",
        )
    for pts in [
        [
            (0.02, -1.39, 1.63),
            (-0.56, -1.12, 1.63),
            (-0.53, 0.16, 1.63),
            (0.47, 0.31, 1.63),
            (1.53, -0.58, 1.63),
        ],
        [
            (0.02, -1.39, 1.63),
            (-1, -1.12, 1.63),
            (-1.03, 0.96, 1.63),
            (0.0, 2.83, 1.63),
            (1.05, 2.93, 1.63),
        ],
    ]:
        line(
            "Other proposed routes, illustrative",
            pts,
            "optic_dim",
            0.028,
            0.25,
            "Photonic routing plane",
            True,
        )
    # Elevated top carrier is a PCB perimeter with restrained planes under parts.
    for x in (-3.24, 3.24):
        cub(
            "Component plane edge",
            (x, 0, 2.68),
            (0.19, 7.96, 0.13),
            "lightpcb",
            0.055,
            "Component plane",
        )
    for y in (-3.89, 3.89):
        cub(
            "Component plane edge",
            (0, y, 2.68),
            (6.64, 0.19, 0.13),
            "lightpcb",
            0.055,
            "Component plane",
        )
    for p, d in [((-1.78, 0, 2.68), (2.75, 7.65, 0.11)), ((2.12, 0, 2.68), (2.02, 7.65, 0.11))]:
        cub("Raised PCB device carrier", p, d, "pcb", 0.095, "Component plane")
    package("Processor", -1.25, -1.64, 2.72, 1.69, 1.57)
    package("Accelerator", -1.39, 1.43, 2.72, 2.55, 1.68, "metal", True)
    package("Fabric management controller", 1.89, 1.6, 2.72, 0.78, 0.78, "body")
    package("Storage controller", 1.97, 2.83, 2.72, 1.29, 0.64, "mint")
    for i in range(4):
        xx = 1.3 + i * 0.37
        cub(
            "Local electronic memory card",
            (xx, -1.82, 2.88),
            (0.18, 1.65, 0.31),
            "mint",
            0.04,
            "Electronic endpoints",
        )
        for j in range(4):
            cub(
                "Memory package",
                (xx, -2.38 + j * 0.37, 3.06),
                (0.15, 0.21, 0.10),
                "body",
                0.02,
                "Electronic endpoints",
            )
    for x, y in [(0.02, -1.39), (0.02, 0.96), (1.54, -0.58), (1.05, 2.94)]:
        eoi("Proposed E/O converter", x, y, 2.73)
        line(
            "Illustrative optical layer transition",
            [(x, y, 2.73), (x, y, 1.63)],
            "optic",
            0.03,
            0.8,
            "Electro-optical interfaces",
        )
    for x, y in [
        (-2.80, -2.95),
        (-2.80, -2.46),
        (-2.8, -1.97),
        (-2.8, -1.48),
        (2.77, -2.75),
        (2.77, -2.30),
    ]:
        cyl(
            "Power delivery component",
            (x, y, 2.91),
            0.115,
            0.38,
            "metal",
            "Electrical support plane",
            0.42,
        )
        cyl(
            "Power delivery component cap",
            (x, y, 3.113),
            0.112,
            0.024,
            "power",
            "Electrical support plane",
        )
    for x, y in [(-2.88, 1.26), (-2.88, 1.82), (-2.88, 2.38), (-2.88, 2.94), (2.74, 2.72)]:
        cub(
            "Generic external interface",
            (x, y, 2.93),
            (0.40, 0.36, 0.43),
            "secondary",
            0.055,
            "Electronic endpoints",
        )
    left = -6.86
    overlay(
        cam, "Kicker", "OMA   /   OPTICAL MOTHERBOARD ARCHITECTURE", (left, 4.48), 0.169, "optic"
    )
    overlay(cam, "Title", "01  Exploded architecture", (left, 3.96), 0.388, "text")
    overlay(
        cam,
        "Subtitle",
        "Electronic endpoints, proposed optics, and electrical support.",
        (left, 3.62),
        0.153,
        "sub",
    )
    legend(cam, 15.05)
    return s


def focused():
    s, cam = configure(
        "02 Proposed processor to accelerator link", (0, -8.0, 11), (0, 0, 0.30), 12.5
    )
    cub(
        "Research link schematic platform",
        (0, 0, 0.03),
        (10.3, 3.67, 0.18),
        "pcb",
        0.17,
        "Optical link schematic",
    )
    cub(
        "Research link platform accent",
        (0, 0, 0.135),
        (10.05, 3.37, 0.035),
        "lightpcb",
        0.12,
        "Optical link schematic",
    )
    for x in (-4.71, 4.71):
        for y in (-1.47, 1.47):
            cyl(
                "Schematic mounting reference",
                (x, y, 0.17),
                0.11,
                0.07,
                "metal",
                "Optical link schematic",
                0.6,
            )
            cyl(
                "Schematic mounting reference center",
                (x, y, 0.215),
                0.06,
                0.025,
                "body",
                "Optical link schematic",
            )
    package("Processor", -3.69, 0.03, 0.15, 1.65, 1.41)
    package("Accelerator", 3.69, 0.03, 0.15, 1.75, 1.41, "metal", True)
    eoi("Source electro-optical interface", -1.82, 0.03, 0.15, 0.87, 0.87)
    eoi("Destination electro-optical interface", 1.82, 0.03, 0.15, 0.87, 0.87)
    for i in range(5):
        y = (i - 2) * 0.106
        for sign in (-1, 1):
            line(
                "Electrical data segment",
                [
                    (sign * 2.90, y - 0.06, 0.19),
                    (sign * 2.47, y - 0.06, 0.19),
                    (sign * 2.27, y, 0.19),
                ],
                "copper",
                0.026,
                0.28,
                "Optical link schematic",
            )
    for y in (-0.126, 0.19):
        line(
            "Conceptual optical lane",
            [(-1.55, y, 0.24), (-1.27, y, 0.29), (1.27, y, 0.29), (1.55, y, 0.24)],
            "optic",
            0.062,
            1.55,
            "Optical link schematic",
        )
    for x in (-0.75, 0.18, 0.93):
        line(
            "Optical direction cue",
            [(x - 0.07, 0.106, 0.36), (x + 0.065, 0.19, 0.36), (x - 0.07, 0.274, 0.36)],
            "silver",
            0.022,
            0.75,
            "Optical link schematic",
        )
    for x in (-0.93, -0.18, 0.75):
        line(
            "Optical direction cue",
            [(x + 0.07, -0.210, 0.36), (x - 0.065, -0.126, 0.36), (x + 0.07, -0.042, 0.36)],
            "silver",
            0.022,
            0.75,
            "Optical link schematic",
        )
    for ys in (-1.38, -1.24):
        for x in (-3.76, -1.84, 1.84, 3.76):
            line(
                "Electrical support branches",
                [(x, ys, 0.17), (x, -0.71, 0.17)],
                "power",
                0.024,
                0,
                "Electrical support",
            )
        line(
            "Shared electrical support",
            [(-4.39, ys, 0.17), (4.39, ys, 0.17)],
            "power",
            0.032,
            0.05,
            "Electrical support",
        )
    for x, label in [
        (-3.70, "PROCESSOR"),
        (-1.80, "E/O"),
        (0.0, "OPTICAL PAYLOAD"),
        (1.80, "O/E"),
        (3.70, "ACCELERATOR"),
    ]:
        tag(cam, "Signal chain label", (x, 0.98, 0.38), label, "CENTER")
    left = -5.69
    overlay(cam, "Kicker", "OMA   /   HIGH-SPEED LINK RESEARCH", (left, 3.70), 0.160, "optic")
    overlay(cam, "Title", "02  Where the signal changes medium", (left, 3.22), 0.342, "text")
    overlay(
        cam,
        "Subtitle",
        "A proposed processor-to-accelerator link, with electrical support retained.",
        (left, 2.89),
        0.146,
        "sub",
    )
    overlay(
        cam,
        "Qualification",
        "No throughput, protocol compatibility, or measured hardware result is implied.",
        (left, -2.86),
        0.14,
        "sub",
    )
    legend(cam, 12.5)
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("oma-figures"))
    p.add_argument("--skip-render", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    dummy = bpy.context.scene
    scenes = ((explode(), "oma-exploded"), (focused(), "oma-link"))
    bpy.data.scenes.remove(dummy)
    bpy.context.window.scene = scenes[0][0]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "oma-showcase.blend"), compress=True)
    if not args.skip_render:
        for scene, key in scenes:
            bpy.context.window.scene = scene
            scene.render.filepath = str(out / (key + ".png"))
            bpy.ops.render.render(write_still=True, scene=scene.name)


if __name__ == "__main__":
    main()
