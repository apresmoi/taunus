"""A continuous surface from the edge of the road to the Sierras."""
import gzip
import json
import struct

import numpy as np
import shapely
from PIL import Image
from route import bridge, grade, left, points
from sources import bands, heights, sample, simulation, world


def fields():
    # Stretch the reflectances for daylight, preserving the sharp field boundaries.
    canvas = Image.new('RGB', (3000, 2700))
    for first in range(0, 2700, 100):
        blue, green, red, infrared = bands[:, first:first + 100].astype('f4')
        leaf = np.clip((infrared - red) / (infrared + red + 1), 0, 1)
        colour = np.stack([38 + .095 * red, 36 + .087 * green + 15 * leaf, 21 + .095 * blue], axis=2)
        canvas.paste(Image.fromarray(np.clip(colour, 14, 226).astype('u1')), (0, first))
    canvas.save(world / 'fields.webp', quality=76, method=6)
    canvas.resize((1500, 1350), Image.Resampling.LANCZOS).save(world / 'fields-small.webp', quality=80)


def mesh(phone):
    # Sparse points in the distance, then the same filtered 20 m grid the car uses.
    stride = 120 if phone else 80
    x, z = np.meshgrid(np.arange(-8900, 20999, stride), np.arange(-4900, 21999, stride))
    far = (x < -2600) | (x > 1800) | (z < -3600) | (z > 3400)
    outer = np.column_stack((x[far], z[far], sample(heights, x[far], z[far]) - 250))
    changes = np.array(json.loads((simulation / 'heights.json').read_text())['changes']).reshape(351, 221)
    grid = changes.cumsum(axis=0).cumsum(axis=1)
    x, z = np.meshgrid(np.arange(-2600, 1801, 20), np.arange(-3600, 3401, 20))
    # Keep the ground below the finer road mesh, including at the bottom of the ditch.
    distance = np.full(x.shape, np.inf)
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            px, pz = points[::4].T
            i, j = np.rint((px + 2600) / 20).astype(int) + dx, np.rint((pz + 3600) / 20).astype(int) + dz
            np.minimum.at(distance, (j, i), np.hypot(x[j, i] - px, z[j, i] - pz))
    keep = distance > 23
    if phone:
        keep &= (distance < 80) | ((x % 40 == 0) & (z % 40 == 0))
    middle = np.column_stack((x[keep], z[keep], grid[keep] / 100))
    centre = []
    for side in [-23, -16, -10, 0, 10, 16, 23]:
        px, pz = (points + side * left).T
        i, j = (px + 2600) / 20, (pz + 3600) / 20
        u, v = i.astype(int), j.astype(int)
        a, b = i - u, j - v
        y = ((1 - b) * ((1 - a) * grid[v, u] + a * grid[v, u+1]) +
             b * ((1 - a) * grid[v+1, u] + a * grid[v+1, u+1])) * .01
        if abs(side) < 15:
            # The deepest ditches reach a metre and a half below the crown.
            y = grade - 2.68
        elif abs(side) < 20:
            y = (grade + y) / 2 - .94
        else:
            y -= .14
        # The banks of the stream already fall away before the deck begins.
        y[bridge[0]-8:bridge[1]+9] -= 3.2
        centre.append(np.column_stack((px, pz, y))[::6 if phone else 4])
    cloud = np.vstack([outer, middle, *centre])
    # Integer half metres horizontally, centimetres vertically. Sort for delta coding.
    packed = np.round((cloud + [10000, 5000, 80]) * [2, 2, 50]).astype('<u2')
    _, indices = np.unique(packed[:, :2], axis=0, return_index=True)
    packed = packed[indices]
    keys = packed[:, 0].astype('i8') * 65536 + packed[:, 1]
    triangles = shapely.delaunay_triangles(shapely.multipoints(packed[:, :2]))
    corners = shapely.get_coordinates(triangles).reshape(-1, 4, 2)[:, :3]
    faces = np.searchsorted(keys, corners[:, :, 0] * 65536 + corners[:, :, 1])
    faces.sort(axis=1)
    faces = faces[np.lexsort((faces[:, 1], faces[:, 0]))]
    print('points and faces', len(packed), len(faces))
    faces[:, 1:] -= faces[:, :1]
    faces[1:, 0] = np.diff(faces[:, 0])
    assert faces.max() < 65536
    path = world / ('ridges-small.bin' if phone else 'ridges.bin')
    # Every column by itself, that of the points as changes from one to the next, and the low bytes apart from the high ones
    changes = np.diff(packed.astype('i8'), axis=0, prepend=0)
    columns = [table[:, i] % 65536 for table in (changes, faces) for i in range(3)]
    raw = struct.pack('<I', len(packed)) + b''.join((column >> shift & 255).astype('u1').tobytes() for column in columns for shift in (0, 8))
    path.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))


if __name__ == '__main__':
    fields()
    mesh(True)
    mesh(False)
