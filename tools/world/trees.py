"""Estimated architecture in metres. Blender Z is up, X is road-world X."""
from math import cos, sin, tau, exp
from random import Random
from mathutils import Vector
import numpy as np

# Plane, willow, ombu, casuarina, gums, two poplars, four more gums.
heights = [12, 11, 10, 17, 20, 24, 16, 28, 19, 22, 12, 21, 25, 18]
barks = ['bark_bluegum', 'eucalyptus_bark', 'bark_platanus', 'bark_willow']
up = Vector((0, 0, 1))


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


def grow(index):
    random = Random(589 + index * 511)
    between = random.uniform
    height = heights[index]
    narrow = index in (3, 8, 9)
    broad = index < 3
    spread = [.49, .47, .59, .19, .32, .39, .33, .29, .108, .138, .26, .38, .31, .37][index]
    lean = radial(between(0, tau)) * (.16 if index == 6 else between(.024, .116) if not narrow else .016)
    paths, sprays = [], []
    phase = between(0, tau)

    def branch(start, direction, length, order, dead):
        path = [start]
        steps = 5 if order >= 2 else 3
        for step in range(steps):
            direction = (direction + radial(between(0, tau)) * between(.1, .34)
                         + up * (between(-.12, .22) if index != 1 or order > 1 else -.31)).normalized()
            delta = direction * length / steps
            if narrow:
                delta.x *= .65 if index == 3 else .42
                delta.y *= .65 if index == 3 else .42
            path.append(path[-1] + delta)
        load = 1
        if order:
            for i in range(3 if order != 2 else 4):
                angle = between(-.65, .65) + phase + 2.4 * i + length * 5
                shoot = (direction * .74 + radial(angle) * between(.55, 1.24) + up * between(-.48, .52)).normalized()
                load += branch(path[-1 - i % 3], shoot, length * between(.52, .81), order - 1, dead)
        elif not dead:
            for i in range(5):
                angle = between(0, tau)
                # Alternate tips and axils, anchoring each hanging spray by its top.
                joint = path[-1 - i % 3].lerp(path[-2 - i % 3], between(0, .46))
                angle += between(-.28, .28)
                size = between(.52, .82)
                tip = joint - up * (.30 * size)
                sprays.append([*tip, angle, size, 18 + random.randrange(6) if index in (0, 2, 8, 9) else random.randrange(18)])
        radius = .009 * load ** .56
        paths.append([(point, radius * (1 - .78 * i / steps)) for i, point in enumerate(path)])
        return load

    trunk = [Vector((0, 0, -.32))]
    loads = []
    drift = Vector()
    base = .13 if broad or narrow else between(.18, .38)
    for i in range(19):
        fraction = (base * (i + 1) / 5 if i < 5 else base + (1 - base) * (i - 4) / 14)
        rise = fraction * height - trunk[-1].z
        drift = drift * .64 + radial(between(0, tau)) * (.037 if narrow else .151)
        point = trunk[-1] + (up + lean * fraction + drift * (.32 + .91 * fraction)) * rise
        trunk.append(point)
        load = 1
        if i >= 4:
            angle = phase + i * 2.4 + between(-.63, .63)
            reach = spread * height * between(.78, 1.27) * max(0, 1 - fraction ** 3) ** .55
            lift = (1 - fraction) * height * between(.19, .64)
            if index in (5, 11) and i == 5:
                lift = height * .59
            dead = (index == 12 and cos(angle) < -.12) or (i < 10 and random.random() < .15)
            vector = radial(angle) * reach + up * lift
            if i == 18:
                vector = up + radial(angle) * .57
            load += branch(point, vector.normalized(), max(.32, vector.length * .53), 3, dead)
        loads.append(load)
    remaining = sum(loads)
    stem = []
    for point, load in zip(trunk, [0] + loads):
        radius = height * .0164 * (remaining / sum(loads)) ** .52
        radius *= min(1, (1.01 - point.z / height) * 8)
        stem.append((point, radius * (.94 + .64 * exp(-max(point.z, 0) * 2.8))))
        remaining -= load
    paths.insert(0, stem)
    # Estimate sky and direct visibility by accumulating projected leaf area along two rays.
    data = np.array(sprays)
    shade = np.zeros(len(data))
    for slope, weight in [(0, .43), (.903, .57)]:
        bins = np.floor((data[:, :2] + data[:, 2:3] * [slope, .034 * slope]) * 1.6).astype(int)
        grid = {}
        for i in np.argsort(-data[:, 2]):
            x, y = bins[i]
            shade[i] += weight * exp(-grid.get((x, y), 0) * .21)
            for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, 1), (0, -1)]:
                key = x + dx, y + dy
                grid[key] = grid.get(key, 0) + (1 if not dx and not dy else .18)
    return paths, np.column_stack((data, shade))


def spray(seed):
    random = Random(seed + 37)
    between = random.uniform
    faces = []
    for arm in range(3):
        origin = Vector((0, 0, .30))
        tip = Vector(((arm - 1) * between(.17, .32), between(-.14, .14), between(-.17, .11)))
        faces.append([origin, origin + Vector((.007, 0, 0)), tip + Vector((.002, 0, 0)), tip])
        for i in range(8):
            root = origin.lerp(tip, (i + 1) / 8)
            angle = i * 2.4 + seed + arm
            length = between(.12, .18) / .68
            axis = (radial(angle) * between(.18, 1.34) - up).normalized() * length
            width = radial(angle + 1.57) * between(.019, .042)
            if seed >= 18:
                width *= 2.2
                axis *= .73
            bend = radial(angle) * .042
            middle = root + axis * .47 + bend
            shoulder = root + axis * .22 + bend * .62
            end = root + axis * .78 + bend * .64
            faces.extend([[root, shoulder + width * .7, middle + width, middle],
                          [root, middle, middle - width, shoulder - width * .7],
                          [middle + width, end + width * .57, root + axis, middle],
                          [middle, root + axis, end - width * .57, middle - width]])
    return faces
