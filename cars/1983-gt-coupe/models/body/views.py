"""Render the built model from all around, also from angles no photo has.

  tools/heavy blender -b --factory-startup --python-exit-code 1 --python cars/1983-gt-coupe/models/body/views.py [-- name ...]

Writes renders/view-<name>.jpg from taunus-coupe.glb, so it also tests the exported file. The model carries no baked
reflections: the soft light and its mirror images come from the studio built here.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

here = Path(__file__).resolve().parent
AIM = (0, .62, 0)
# name: camera, what it looks at, lens in mm, nodes that stand open (coordinates of the car: x driver, y up, z forward)
VIEWS = {
    "front-left": ((4.6, 1.5, 5.6), AIM, 50, ()), "front-right": ((-4.6, 1.5, 5.6), AIM, 50, ()),
    "rear-left": ((4.6, 1.7, -5.6), AIM, 50, ()), "rear-right": ((-4.6, 1.7, -5.6), AIM, 50, ()),
    "left": ((11, 1.0, 0), AIM, 80, ()), "right": ((-11, 1.0, 0), AIM, 80, ()), "front": ((0, .9, 9), AIM, 120, ()), "rear": ((0, 1.0, -9), AIM, 120, ()),
    "above": ((.01, 12, 0), AIM, 85, ()), "above-front": ((2.2, 4.6, 5.2), AIM, 48, ()), "above-rear": ((-2.2, 4.6, -5.2), AIM, 48, ()),
    "open-front": ((3.6, 2.1, 5.0), (0, .75, .4), 50, ("hood", "driver-door", "passenger-door")),
    "open-rear": ((-3.4, 2.2, -5.0), (0, .75, -.5), 50, ("boot-lid", "driver-door", "passenger-door")),
    "bay": ((1.0, 2.0, 2.9), (0, .72, 1.25), 42, ("hood",)), "door": ((3.4, 1.5, -.9), (.75, .75, .1), 45, ("driver-door",)),
    "nose": ((1.0, .85, 3.9), (.25, .60, 1.9), 60, ()), "tail": ((-1.3, 1.0, -4.2), (-.35, .70, -2.1), 60, ()),
    "wheel": ((2.6, .55, 1.9), (.8, .36, 1.29), 70, ()),
}


def blender(p):
    return Vector((p[0], -p[2], p[1]))


def light(name, at, aim, size, power):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.shape, lamp.size, lamp.size_y, lamp.energy = "RECTANGLE", *size, power
    item = bpy.data.objects.new(name, lamp)
    item.location = blender(at)
    item.rotation_euler = (blender(aim) - blender(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(item)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here / "taunus-coupe.glb"))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 48
scene.eevee.use_raytracing = True
scene.render.resolution_x, scene.render.resolution_y = 1500, 900
scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 90
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .25

world = bpy.data.worlds.new("studio")
scene.world = world
if world.node_tree is None:
    world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.75, .78, .82, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .35
# floor and backdrop in one piece: a wide bowl, so that no horizon crosses the picture
sides, profile = 96, [(0, 0), (6, 0), (13, 0)] + [(13 + 9 * math.sin(a), 9 - 9 * math.cos(a)) for a in (.2, .4, .6, .8, 1.0, 1.2, 1.4, 1.57)] + [(22, 20)]
points = [(r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), h) for r, h in profile for k in range(sides)]
faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(profile) - 1) for k in range(sides)]
bowl = bpy.data.meshes.new("studio")
bowl.from_pydata(points, [], faces)
bowl.polygons.foreach_set("use_smooth", [True] * len(faces))
ground = bpy.data.materials.new("ground")
if ground.node_tree is None:
    ground.use_nodes = True
shader = next(n for n in ground.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value, shader.inputs["Roughness"].default_value = (.50, .51, .52, 1), 1
shader.inputs["Specular IOR Level"].default_value = 0
shader.inputs["Emission Color"].default_value, shader.inputs["Emission Strength"].default_value = (.55, .57, .60, 1), .32
bowl.materials.append(ground)
scene.collection.objects.link(bpy.data.objects.new("studio", bowl))
light("roof", (0, 6, 0), (0, 0, 0), (2.4, 7), 620)
light("left", (7, 3.6, 1), (0, .6, 0), (1.2, 7), 420)
light("right", (-7, 3.6, -1), (0, .6, 0), (1.2, 7), 420)
light("front", (0, 3.2, 8), (0, .6, 0), (6, 1.0), 320)
light("rear", (0, 3.2, -8), (0, .6, 0), (6, 1.0), 320)

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
rest = {o.name: o.matrix_world.copy() for o in scene.objects if "hinge" in o}
wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(VIEWS)
(here / "renders").mkdir(exist_ok=True)
for name in wanted:
    at, aim, lens, opened = VIEWS[name]
    for key, matrix in rest.items():
        item = bpy.data.objects[key]
        item.matrix_world = matrix
        if key in opened or item.get("with") in opened:
            line = item["hinge"]
            p, axis = blender(line["point"]), blender(line["axis"])
            item.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(line["open"]), 4, axis) @ Matrix.Translation(-p) @ matrix
    camera.location = blender(at)
    camera.rotation_euler = (blender(aim) - blender(at)).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens
    scene.render.filepath = str(here / "renders" / f"view-{name}.jpg")
    bpy.ops.render.render(write_still=True)
