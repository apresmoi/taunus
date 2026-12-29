"""Run after cattle.mjs with the same GLB folder and intermediate JSON. Needs Pillow and numpy."""
import gzip
import io
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

output = Path('web/public/world/cattle')
source = (Path(sys.argv[1]) / '99d333e3.glb').read_bytes()
end = struct.unpack_from('<I', source, 12)[0] + 20
file = json.loads(source[20:end])
view = file['bufferViews'][file['images'][0]['bufferView']]
coat = Image.open(io.BytesIO(source[end + 8 + view.get('byteOffset', 0):])).convert('RGB')
coat.thumbnail((1536, 1536))
coat.save(output / 'coat.webp', quality=88)
body = json.loads(Path(sys.argv[2]).read_text())
faces = np.array(body['faces'], '<u2').reshape(-1, 3)
reduced = np.array(body['reduced'], '<u2')
uv = np.array(body['uv'], '<f4').reshape(-1, 2)
# Estimated 1.37 m at the withers. Centre between the two pairs of hooves.
side, y, forward = np.array(body['points']).reshape(-1, 3).T * .1
x, z = forward + .45, -side
_, seam = np.unique(np.round([x, y, z], 5).T, axis=0, return_inverse=True)


def smooth(low, high, value):
    weight = np.clip((value - low) / (high - low), 0, 1)
    return weight ** 2 * (3 - 2 * weight)


def pose(frame):
    # Transfer the head and forefoot tracks to the shorter neck and longer stride of the photo mesh.
    head, tip, left, right = frame
    bend = np.clip((160 - head[1]) / 94, -.08, 1.06)
    neck = smooth(.48, 1.2, x + .32 * (y - 1)) * smooth(.52, .96, y)
    angle = neck * (bend * .96 + (24 - tip[1] + head[1]) * .003)
    reach, height = x - .65, y - 1.06
    along = .65 + reach * np.cos(angle) + height * np.sin(angle)
    up = 1.06 + height * np.cos(angle) - reach * np.sin(angle) - .065 * neck * bend
    across = z - neck * (head[0] + (tip[0] - head[0]) * (x - 1.25)) * .007
    leg = smooth(.65, .08, y) * smooth(.27, .57, x)
    along += leg * (np.where(z < 0, left[2], right[2]) - 14) * .006
    up += leg * np.maximum(0, np.where(z < 0, left[1], right[1]) - 20) * .006
    return np.stack([along, up, across], axis=1)


def normals(points):
    first, second, third = points[faces].transpose(1, 0, 2)
    area = np.cross(second - first, third - first)
    total = np.zeros_like(points)
    for corner in faces.T:
        np.add.at(total, seam[corner], area)
    normal = total[seam]
    return normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)


poses = np.stack([pose(frame) for frame in body['frames']])
directions = np.stack([normals(points) for points in poses])
# Transpose before compression so that the many stationary samples are neighbours.
with open(output / 'movement.bin', 'wb') as out:
    with gzip.GzipFile(fileobj=out, mode='wb', mtime=0) as stream:
        stream.write(struct.pack('<III', len(x), faces.size, reduced.size))
        for data in (uv, faces, reduced, poses.transpose(1, 0, 2).astype('<f2'),
                     np.rint(directions.transpose(1, 0, 2) * 127 + 128).astype('u1')):
            stream.write(data.tobytes())

# The distant views store coat brightness and the white markings separately.
atlas = Image.new('RGBA', (128 * 16, 72 * 3))
samples = np.asarray(coat)[tuple((uv[:, ::-1] * (np.array(coat.size[::-1]) - 1)).astype(int).T)]
for row, frame in enumerate([0, 14, 0]):
    along, up, across = poses[frame].T
    if row == 2:
        up = np.maximum(.025, up - .49)
    colors = np.stack([samples[:, 0], samples[:, 1], directions[frame, :, 1] * 110 + 128], axis=1)
    paint = colors[faces].mean(axis=1).astype(int).tolist()
    for i in range(16):
        angle = i * np.pi / 8
        depth = along * np.sin(angle) + across * np.cos(angle)
        horizontal = along * np.cos(angle) - across * np.sin(angle)
        points = np.stack([64 + horizontal * 34, 64 - up * 34], axis=1)
        tile = Image.new('RGBA', (128, 72))
        brush = ImageDraw.Draw(tile)
        for index in np.argsort(depth[faces].mean(axis=1)):
            brush.polygon(points[faces[index]].flatten().tolist(), tuple(paint[index]))
        atlas.paste(tile, (128 * i, 72 * row))
atlas.save(output / 'views.webp', lossless=True)
