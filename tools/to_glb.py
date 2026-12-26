"""Convert a reconstructed .usdz into a web-ready .glb.

Usage: blender -b --python to_glb.py -- in.usdz out.glb [move.json]

move.json holds a 4x4 matrix ("matrix", row by row) that carries the model into other coordinates,
so that a rebuilt model can take the place of an older one.
"""
import json
import sys

import bpy
from mathutils import Matrix

MAX_TRIANGLES = 250_000
TEXTURE_SIZE = 4096
# Blender has Z up; the model file and the website have Y up.
Y_TO_Z = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

source, target, *rest = sys.argv[sys.argv.index("--") + 1:]
move = Matrix(json.load(open(rest[0]))["matrix"]) if rest else Matrix.Identity(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=source)

for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        continue
    world = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = Y_TO_Z @ move @ Y_TO_Z.inverted() @ world
    triangles = len(obj.data.polygons)
    if triangles > MAX_TRIANGLES:
        obj.modifiers.new("Decimate", "DECIMATE").ratio = MAX_TRIANGLES / triangles
    print(f"{obj.name}: {triangles} triangles")

for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        bpy.data.objects.remove(obj)

for image in bpy.data.images:
    if image.size[0] > TEXTURE_SIZE:
        image.scale(TEXTURE_SIZE, TEXTURE_SIZE)

bpy.ops.export_scene.gltf(
    filepath=target,
    export_format="GLB",
    export_image_format="JPEG",
    export_jpeg_quality=88,
    export_apply=True,
    export_animations=False,
)
