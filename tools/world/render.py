"""Run in Blender from the download directory."""
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 2
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 640
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Overcast fill')
scene.world.color = (.63, .72, .85)
bpy.ops.object.light_add(type='SUN', rotation=(.6, -.65, -.4))
bpy.context.object.data.energy = 3.2
bpy.context.object.data.angle = .15
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.type = 'ORTHO'
for name, variants in [('grass_medium_01', ['large_b', 'mid_b']), ('searsia_lucida', ['a', 'b', 'c', 'd'])]:
    bpy.ops.import_scene.gltf(filepath=str(Path(name + '.gltf').resolve()))
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.hide_render = True
    for variant in variants:
        obj = bpy.data.objects[name + '_' + variant + '_LOD0']
        obj.hide_render = False
        center = obj.matrix_world @ (sum((Vector(point) for point in obj.bound_box), Vector()) / 8)
        direction = Vector((0, -1, .11 if name.startswith('grass') else .48))
        camera.location = center + direction * 6
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = max(obj.dimensions) * 1.09
        scene.render.filepath = str((Path('renders') / (variant + '.png')).resolve())
        bpy.ops.render.render(write_still=True)
        obj.hide_render = True
