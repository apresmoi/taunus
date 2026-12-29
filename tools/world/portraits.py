"""Render each tree in place. Only the camera moves."""
import bpy
import sys
from pathlib import Path
from math import tau, sin, cos
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from trees import grow, spray, heights, barks, radial, up, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.render.use_persistent_data = True
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 2
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Kloofendal')
scene.world.use_nodes = True
nodes = scene.world.node_tree.nodes
link = scene.world.node_tree.links.new
sky = nodes.new('ShaderNodeTexEnvironment')
sky.image = bpy.data.images.load(str(Path('sky.hdr').resolve()))
mapping = nodes.new('ShaderNodeMapping')
mapping.inputs['Rotation'].default_value[2] = tau * (.5 - 389 / 4096) - .037
link(nodes.new('ShaderNodeTexCoord').outputs['Generated'], mapping.inputs[0])
link(mapping.outputs[0], sky.inputs[0])
link(sky.outputs[0], nodes['Background'].inputs[0])
nodes['Background'].inputs[1].default_value = 1.05
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.clip_end = 200
materials = []
for name in barks + ['mature', 'silver', 'flush']:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    materials.append(material)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    finish = nodes['Principled BSDF']
    if name in barks:
        scan = nodes.new('ShaderNodeTexImage')
        scan.image = bpy.data.images.load(str(Path(name + '.jpg').resolve()))
        tint = nodes.new('ShaderNodeMixRGB')
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (2.9, 3.1, 3.4, 1) if len(materials) <= 2 else (1.4, 1.4, 1.4, 1)
        link(scan.outputs[0], tint.inputs[1])
        link(tint.outputs[0], finish.inputs[0])
        continue
    color = [( .106, .164, .042, 1), (.17, .236, .079, 1), (.29, .128, .062, 1)][len(materials)-5]
    finish.inputs[0].default_value = color
    finish.inputs['Roughness'].default_value = .48
    through = nodes.new('ShaderNodeBsdfTranslucent')
    through.inputs[0].default_value = color
    mix = nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .34
    link(finish.outputs[0], mix.inputs[1])
    link(through.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes['Material Output'].inputs[0])


def model(faces, colors, coords=None):
    mesh = bpy.data.meshes.new('Crown')
    vertices = np.asarray(faces, dtype=np.float32).reshape(-1, 3)
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set('co', vertices.ravel())
    mesh.loops.add(len(vertices))
    mesh.loops.foreach_set('vertex_index', np.arange(len(vertices), dtype=np.int32))
    mesh.polygons.add(len(vertices)//4)
    mesh.polygons.foreach_set('loop_start', np.arange(0, len(vertices), 4, dtype=np.int32))
    for material in materials:
        mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index', np.array(colors, dtype=np.int32).ravel())
    mesh.update()
    if coords is not None:
        mesh.uv_layers.new().data.foreach_set('uv', np.array(coords, dtype=np.float32).ravel())
    obj = bpy.data.objects.new('Tree', mesh)
    scene.collection.objects.link(obj)
    return obj


def render(name, size, location, target, span):
    scene.render.resolution_x = scene.render.resolution_y = size
    camera.location = location
    camera.rotation_euler = (target - location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 36 * (target - location).length / span
    scene.render.filepath = str(Path(name + '.png').resolve())
    bpy.ops.render.render(write_still=True)


def clear():
    for obj in list(scene.objects):
        if obj.type == 'MESH':
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)


templates = np.array([spray(i) for i in range(24)])
rng = np.random.default_rng(243)
def foliage(points):
    faces = templates[points[:, 5].astype(int)] * points[:, None, None, 4:5]
    angle = points[:, None, None, 3]
    x, y = faces[..., 0].copy(), faces[..., 1].copy()
    faces[..., 0] = x * np.cos(angle) - y * np.sin(angle)
    faces[..., 1] = y * np.cos(angle) + x * np.sin(angle)
    colors = rng.choice([4, 5, 6], (len(points), 99), p=[.67, .30, .03])
    colors[:, ::33] = 3
    model(faces + points[:, None, None, :3], colors)


foliage(np.array([[i%5-2, 0, 2-i//5, 0, 1, i] for i in range(24)]))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5
render('twigs', 1280, Vector((0, -10, 0)), Vector(), 5)
camera.data.type = 'PERSP'
clear()
for index, height in enumerate(heights):
    paths, points = grow(index)
    faces, coords, colors = [], [], []
    wood = [2, 3, 3, 3, 0, 1, 0, 1, 3, 3, 1, 0, 1, 0][index]
    with open(f'stem-{index}.bin', 'wb') as file:
        for path in paths:
            file.write(bytes([len(path)]))
            np.array([[*point, radius] for point, radius in path], '<f4').tofile(file)
            side = Vector((1, 0, 0))
            distance = 0
            repeat = [1.82, 1.81, 1.5, 1][wood]
            wraps = max(1, round(tau * path[1][1] / repeat))
            for i, (point, radius) in enumerate(path):
                axis = (path[min(i+1, len(path)-1)][0] - path[max(i-1, 0)][0]).normalized()
                normal = axis.cross(side).normalized()
                side = normal.cross(axis)
                ring = [point + (side*cos(j*tau/16) + normal*sin(j*tau/16))*radius for j in range(16)]
                if i:
                    end = distance + (point - path[i-1][0]).length
                    for j in range(16):
                        faces.append([last[j-1], last[j], ring[j], ring[j-1]])
                        coords.append([(u*wraps/16, v/repeat) for u,v in [(j,distance),(j+1,distance),(j+1,end),(j,end)]])
                        colors.append(wood)
                    distance = end
                last = ring
        file.write(bytes([0]))
        points.astype('<f4').tofile(file)
    model(faces, colors, coords)
    foliage(points)
    for view in range(16):
        render(f'tree-{index}-{view}', 256, radial(view*tau/16-tau/4)*60 + up*1.6, up*height*.5, height*(2.4 if index < 3 else 1.8))
    clear()
