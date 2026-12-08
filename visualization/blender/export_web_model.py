"""Export the exploded OMA illustration for the web; not fabrication geometry."""

import sys
from pathlib import Path

import bpy

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
scene = bpy.data.scenes["01 Exploded system architecture"]
bpy.context.window.scene = scene
collections = [
    "Electrical support plane",
    "Exploded registration",
    "Photonic routing plane",
    "Component plane",
    "Electronic endpoints",
    "Electro-optical interfaces",
]
bpy.ops.object.select_all(action="DESELECT")
for name in collections:
    for obj in scene.collection.children[name].all_objects:
        if obj.type in {"MESH", "CURVE"}:
            obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(out),
    export_format="GLB",
    use_selection=True,
    export_cameras=False,
    export_lights=False,
    export_animations=False,
)
