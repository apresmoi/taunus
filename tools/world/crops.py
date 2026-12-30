"""Grow four crops in metres and render a row of each from the side, with the same Kloofendal daylight as the viewer.

Each strip repeats along its length. Heights, spacing and colours are estimates for the south of Buenos Aires
province at the end of November, when the wheat ripens."""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import bpy
from mathutils import Vector

UP = Vector((0, 0, 1))


class Plants:
    """Triangles and quadrilaterals with a colour of their own."""

    def __init__(self):
        self.points, self.faces, self.colours = [], [], []

    def add(self, points, faces, colour):
        base = len(self.points)
        self.points += [tuple(p) for p in points]
        self.faces += [tuple(base + i for i in face) for face in faces]
        self.colours += [(*colour, 1)] * len(faces)

    def tube(self, path, radii, colour, sides=5):
        points, faces = [], []
        for i, (point, radius) in enumerate(zip(path, radii)):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = along.cross(Vector((.31, .95, .07))).normalized()
            other = along.cross(across)
            for j in range(sides):
                a = 2 * pi * j / sides
                points.append(point + radius * (cos(a) * across + sin(a) * other))
            if i:
                for j in range(sides):
                    k, n = (i - 1) * sides, (j + 1) % sides
                    faces.append((k + j, k + n, k + sides + n, k + sides + j))
        self.add(points, faces, colour)

    def leaf(self, path, widths, colour, fold=.35, rolls=(0, 0)):
        """A blade with a raised midrib, folded along it, that turns over from its foot to its tip."""
        points, faces = [], []
        for i, (point, width) in enumerate(zip(path, widths)):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = along.cross(UP)
            across = across.normalized() if across.length > .01 else Vector((1, 0, 0))
            up = across.cross(along)
            roll = rolls[0] + (rolls[1] - rolls[0]) * i / (len(path) - 1)
            across, up = cos(roll) * across + sin(roll) * up, cos(roll) * up - sin(roll) * across
            points += [point - across * width + up * width * fold, point, point + across * width + up * width * fold]
            if i:
                k = 3 * i - 3
                faces += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
        self.add(points, faces, colour)


def shade(colour, random, spread=.13):
    light = 1 + spread * (2 * random.random() - 1)
    return tuple(channel * light * (1 + .3 * spread * (2 * random.random() - 1)) for channel in colour)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def wheat(plants, length, random):
    for _ in range(int(length * 210)):
        foot = Vector((random.random() * length, random.gauss(0, .14), 0))
        height = random.gauss(.715, .05)
        lean = Vector((random.gauss(0, .075), random.gauss(0, .06), 0))
        ripe = min(1, max(0, random.gauss(.72, .22)))
        straw = shade(mix((.33, .36, .11), (.62, .45, .19), ripe), random)
        stem = [foot + lean * t * t + UP * height * t for t in (0, .3, .6, .85, 1)]
        plants.tube(stem, [.0021, .002, .0018, .0014, .0012], straw, 4)
        for _ in range(3):
            node = random.uniform(.09, .78)
            turn = random.random() * 2 * pi
            out = Vector((cos(turn), sin(turn), 0))
            start, reach = foot + lean * node * node + UP * height * node, random.uniform(.11, .21)
            path = [start + out * reach * t + UP * reach * (.74 * t - 1.5 * t * t) for t in (0, .25, .5, .75, 1)]
            plants.leaf(path, [.004, .0062, .0058, .004, .0005], shade(mix((.24, .31, .09), (.60, .47, .24), ripe), random, .2),
                        rolls=(random.gauss(0, .4), random.gauss(0, 1.3)))
        # A ripe ear nods on its neck. Its awns stand out from both rows of spikelets.
        turn = random.random() * 2 * pi
        nod = Vector((cos(turn), sin(turn), 0)) * random.uniform(.2, 1.1) * ripe
        axis = (UP + nod + lean * 2).normalized()
        gold = shade(mix((.45, .46, .17), (.68, .48, .21), ripe), random)
        ear = [stem[-1] + axis * .083 * t for t in (0, .2, .5, .8, 1)]
        plants.tube(ear, [.0023, .0055, .0063, .0052, .0014], gold, 6)
        across = axis.cross(Vector((.3, .9, .1))).normalized()
        for j in range(9):
            side = across if j % 2 else -across
            start = stem[-1] + axis * (.012 + .008 * j)
            tip = start + (axis + side * random.uniform(.12, .42)).normalized() * random.uniform(.045, .078)
            plants.tube([start, tip], [.0007, .0002], mix(gold, (.86, .72, .45), .5), 3)


def soy(plants, length, random):
    for i in range(int(length / .041)):
        foot = Vector(((i + .6 * random.random()) * .041, random.gauss(0, .09), 0))
        height = random.gauss(.45, .04)
        lean = Vector((random.gauss(0, .07), random.gauss(0, .07), 0))
        plants.tube([foot + lean * t * t + UP * height * t for t in (0, .35, .7, 1)], [.004, .0034, .0026, .0012],
                    shade((.19, .22, .08), random), 5)
        for j in range(14):
            t = .08 + .92 * (j + random.random()) / 14
            turn = j * 2.4 + random.gauss(0, .4)
            out = Vector((cos(turn), sin(turn), 0))
            start = foot + lean * t * t + UP * height * t
            stalk = random.uniform(.07, .16) * (1.25 - .7 * t)
            knee = start + out * stalk + UP * stalk * random.uniform(.55, 1.05)
            plants.tube([start, (start + knee) / 2 + UP * .008, knee], [.0016, .0013, .001], (.25, .31, .11), 3)
            green = shade(mix((.085, .19, .035), (.19, .32, .075), t), random, .24)
            for k in (-1, 0, 1):
                spread = turn + k * random.uniform(.9, 1.3)
                away = Vector((cos(spread), sin(spread), 0))
                size = random.uniform(.052, .083) * (1.12 if k == 0 else 1)
                droop = random.uniform(.1, 1.15)
                path = [knee + away * size * u - UP * size * droop * u * u for u in (0, .18, .42, .68, .88, 1)]
                roll = random.gauss(0, .62)
                plants.leaf(path, [size * w for w in (.05, .27, .36, .28, .13, .01)], shade(green, random, .1), .12, (roll, roll))


def maize(plants, length, random):
    for i in range(int(length / .115)):
        foot = Vector(((i + .45 * random.random()) * .115, (.35 if i % 2 else -.35) + random.gauss(0, .03), 0))
        height = random.gauss(1.8, .09)
        lean = Vector((random.gauss(0, .06), random.gauss(0, .05), 0))
        at = lambda t: foot + lean * t * t + UP * height * t
        plants.tube([at(t) for t in (0, .2, .45, .7, 1)], [.014, .0135, .011, .0085, .004], shade((.22, .28, .09), random), 7)
        turn = random.gauss(0, .5)
        for j in range(12):
            t = .1 + .82 * j / 11
            side = turn + pi * (j % 2) + random.gauss(0, .3)
            out = Vector((cos(side), sin(side), 0))
            reach = random.uniform(.5, .72) * (.62 + .95 * sin(pi * min(1, .16 + .8 * t)) * .6)
            rise = random.uniform(.72, 1.15)
            fall = random.uniform(1., 1.75) * (1.25 - .45 * t)
            path = [at(t) + out * reach * (u - .1 * u ** 3) + UP * reach * (rise * u - fall * u ** 2.2)
                    for u in (0, .1, .22, .36, .5, .64, .78, .9, 1)]
            dry = max(0, .34 - t) * 2.3 * random.random()
            green = shade(mix(mix((.075, .165, .03), (.17, .27, .065), t), (.52, .41, .2), dry), random, .2)
            plants.leaf(path, [.013, .029, .037, .041, .039, .034, .025, .013, .001], green, .3,
                        (random.gauss(0, .2), random.choice((-1, 1)) * random.uniform(.5, 1.9)))
        # The tassel branches from one point above the highest leaf.
        top = at(1)
        plants.tube([top, top + UP * .29], [.0034, .002], (.55, .47, .22), 4)
        for j in range(9):
            side = random.random() * 2 * pi
            out = Vector((cos(side), sin(side), 0))
            start, reach = top + UP * random.uniform(.05, .17), random.uniform(.12, .2)
            path = [start + out * reach * u * .75 + UP * reach * (.95 * u - .45 * u * u) for u in (0, .35, .7, 1)]
            plants.tube(path, [.0026, .0036, .003, .001], shade((.6, .46, .22), random), 4)


def stubble(plants, length, random):
    for i in range(int(length / .021)):
        for _ in range(3):
            foot = Vector((i * .021 + random.gauss(0, .009), random.gauss(0, .017), 0))
            height = min(.262, max(.05, random.gauss(.168, .04)))
            lean = Vector((random.gauss(0, .024), random.gauss(0, .024), 0))
            straw = shade((.62, .48, .27), random, .3)
            plants.tube([foot, foot + lean * .4 + UP * height * .5, foot + lean + UP * height], [.0022, .0021, .0019], straw, 5)
    # Chaff lies where the harvester dropped it.
    for _ in range(int(length * 105)):
        start = Vector((random.random() * length, random.gauss(0, .06), abs(random.gauss(0, .022)) + .003))
        turn, reach = random.random() * 2 * pi, random.uniform(.05, .19)
        end = start + Vector((cos(turn) * reach, sin(turn) * reach, max(-start.z, random.gauss(.006, .025))))
        plants.tube([start, (start + end) / 2 + UP * .004, end], [.0017, .0018, .0014], shade((.7, .56, .33), random, .3), 4)


# Name: what grows, how much of the row the strip shows, its height and how many pixels it has. Metres.
STRIPS = {
    'maize': (maize, 9.2, 2.3, (2048, 512)),
    'wheat': (wheat, 7.36, .92, (2048, 256)),
    'soy': (soy, 5.12, .64, (2048, 256)),
    'stubble': (stubble, 2.24, .28, (2048, 256)),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
scene.cycles.max_bounces = 5
scene.cycles.transparent_max_bounces = 4
scene.cycles.use_denoising = False
scene.render.film_transparent = True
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

# Light comes through a leaf as well as off it.
paint = bpy.data.materials.new('plant')
paint.use_nodes = True
tree = paint.node_tree
tree.nodes.clear()
colour = tree.nodes.new('ShaderNodeVertexColor')
colour.layer_name = 'Colour'
front, back, both, out = (tree.nodes.new('ShaderNode' + kind) for kind in
                          ('BsdfDiffuse', 'BsdfTranslucent', 'MixShader', 'OutputMaterial'))
both.inputs[0].default_value = .31
for shader in (front, back):
    tree.links.new(colour.outputs[0], shader.inputs[0])
tree.links.new(front.outputs[0], both.inputs[1])
tree.links.new(back.outputs[0], both.inputs[2])
tree.links.new(both.outputs[0], out.inputs[0])

for name, (grow, length, height, size) in STRIPS.items():
    plants = Plants()
    grow(plants, length, Random(name))
    # The row goes on past both ends of the picture, so that it joins up with itself.
    count = len(plants.points)
    points = [(x + shift * length, y, z) for shift in (-1, 0, 1) for x, y, z in plants.points]
    faces = [tuple(i + k * count for i in face) for k in range(3) for face in plants.faces]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    layer = mesh.color_attributes.new('Colour', 'FLOAT_COLOR', 'CORNER')
    values = []
    for face, tint in zip(faces, plants.colours * 3):
        values += tint * len(face)
    layer.data.foreach_set('color', values)
    mesh.materials.append(paint)
    crop = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(crop)
    direction = Vector((0, -1, .065))
    camera.location = Vector((length / 2, 0, height / 2)) + direction * 6
    camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    camera.data.ortho_scale = length
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str((Path('crops') / f'{name}.png').resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(crop)
