"""Render grass from the road, with the same Kloofendal daylight as the viewer."""
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 8
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = False
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 512
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Kloofendal')
scene.world.use_nodes = True
nodes = scene.world.node_tree
sky = nodes.nodes.new('ShaderNodeTexEnvironment')
sky.image = bpy.data.images.load(str(Path('kloofendal_48d_partly_cloudy_puresky.hdr').resolve()))
nodes.links.new(sky.outputs[0], nodes.nodes.get('Background').inputs[0])
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.type = 'ORTHO'
for name, variants in {
    'grass_medium_01': ['tall_a_LOD0', 'tall_c_LOD0', 'mid_a_LOD0'],
    'grass_medium_02': ['a', 'c', 'd'],
    'weed_plant_02': ['b_LOD0', 'd_LOD0'],
    'shrub_01': ['a'],
}.items():
    bpy.ops.import_scene.gltf(filepath=str(Path(name + '.gltf').resolve()))
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.hide_render = True
    for variant in variants:
        obj = bpy.data.objects[name + '_' + variant]
        obj.hide_render = False
        center = obj.matrix_world @ (sum((Vector(point) for point in obj.bound_box), Vector()) / 8)
        direction = Vector((0, -1, .065))
        camera.location = center + direction * 6
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = max(obj.dimensions) * 1.12
        scene.render.filepath = str((Path('meadow') / (obj.name + '.png')).resolve())
        bpy.ops.render.render(write_still=True)
        obj.hide_render = True
