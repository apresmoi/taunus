"""The coat of cattle.py once more without its white patches, for cattle of one colour. Needs Pillow and numpy."""
import gzip
from itertools import product
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageFilter

SIZE = 512
CELL = .02  # metres
folder = Path(__file__).parents[2] / 'web/public/world/cattle'
photo = Image.open(folder / 'coat.webp').convert('RGB')
colors = np.asarray(photo, float) / 255
red, green = colors[..., 0], colors[..., 1]
# Hair of that red has much more red than green in it. Everything else is white, dirty or bare skin.
own = Image.fromarray(((red - green > .1) & (green < .48)).astype('u1') * 255)
own = np.asarray(own.filter(ImageFilter.MinFilter(9)), float)[..., None] / 255


def shrink(values):
    return np.stack([np.asarray(Image.fromarray(channel.astype('f4')).resize((SIZE, SIZE), Image.BOX)) for channel in np.moveaxis(values, -1, 0)], axis=-1)


known = shrink(own)
colors = shrink(colors * own) / np.maximum(known, 1e-6)

# Where on the standing cow each pixel lies. The picture is cut into pieces, so that neighbours on her are not always neighbours in it.
data = gzip.decompress((folder / 'movement.bin').read_bytes())
count, full, reduced = struct.unpack_from('<III', data)
uv = np.frombuffer(data, '<f4', count * 2, 12).reshape(-1, 2) * SIZE - .5
faces = np.frombuffer(data, '<u2', full, 12 + count * 8).reshape(-1, 3)
points = np.frombuffer(data, '<f2', count * 48 * 3, 12 + count * 8 + 2 * (full + reduced)).reshape(count, 48, 3)[:, 0].astype(float)
place = np.zeros((SIZE, SIZE, 3))
skin = np.zeros((SIZE, SIZE), bool)
for face in faces:
    corners = uv[face]
    low = np.maximum(0, np.floor(corners.min(axis=0)).astype(int))
    high = np.minimum(SIZE - 1, np.ceil(corners.max(axis=0)).astype(int))
    x, y = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
    first, second = corners[1] - corners[0], corners[2] - corners[0]
    area = first[0] * second[1] - first[1] * second[0]
    if abs(area) < 1e-9:
        continue
    x0, y0 = x - corners[0, 0], y - corners[0, 1]
    b = (x0 * second[1] - y0 * second[0]) / area
    c = (first[0] * y0 - first[1] * x0) / area
    # A little beyond its edges as well, for the pixels between two pieces.
    inside = np.minimum(np.minimum(b, c), 1 - b - c) > -.6 / np.sqrt(abs(area))
    place[y[inside], x[inside]] = (np.stack([1 - b - c, b, c], axis=-1) @ points[face])[inside]
    skin[y[inside], x[inside]] = True

# Average the photographed hair in the space around each place, first widely and then ever more closely.
spots = (place[skin] - points.min(axis=0)) / CELL + 24
shape = tuple(np.ceil(spots.max(axis=0)).astype(int) + 24)
grid = np.zeros(shape + (5,))
np.add.at(grid, tuple(np.rint(spots).astype(int).T),
          np.concatenate([colors[skin] * known[skin], known[skin], np.ones((len(spots), 1))], axis=-1))
waves = np.fft.rfftn(grid, axes=(0, 1, 2))
steps = np.add.outer(np.add.outer(np.fft.fftfreq(shape[0]) ** 2, np.fft.fftfreq(shape[1]) ** 2), np.fft.rfftfreq(shape[2]) ** 2)
hair = np.tile((colors * known).sum(axis=(0, 1)) / known.sum(), (len(spots), 1))
for reach in (.32, .16, .08, .04, .025):
    near = np.fft.irfftn(waves * np.exp(-2 * np.pi ** 2 * (reach / CELL) ** 2 * steps)[..., None], shape, axes=(0, 1, 2))
    base = np.floor(spots).astype(int)
    part = spots - base
    around = sum(near[tuple((base + step).T)] * np.prod(np.where(step, part, 1 - part), axis=1)[:, None] for step in product((0, 1), repeat=3))
    share = np.clip(3 * around[:, 3:4] / np.maximum(around[:, 4:], 1e-6), 0, 1)
    hair += (around[:, :3] / np.maximum(around[:, 3:4], 1e-6) - hair) * share
# What is filled in keeps its brightness. How red that is follows from it, as in the hair that was photographed.
tone = hair[:, :1]
hair = tone * np.concatenate([np.ones_like(tone), .17 + .93 * tone, .1 + .8 * tone], axis=-1)
coat = np.zeros((SIZE, SIZE, 3))
coat[skin] = colors[skin] * known[skin] + hair * (1 - known[skin])
coat[~skin] = coat[skin].mean(axis=0)
# Each piece runs over its edges, for the smaller copies of the picture that are used farther away.
for _ in range(24):
    turns = [(step, axis) for step in (-1, 1) for axis in (0, 1)]
    beside = sum(np.roll(skin, *turn).astype(int) for turn in turns)
    colors = sum(np.roll(coat * skin[..., None], *turn) for turn in turns) / np.maximum(beside, 1)[..., None]
    new = ~skin & (beside > 0)
    coat[new] = colors[new]
    skin |= new
Image.fromarray((np.clip(coat, 0, 1) * 255).astype('u1')).save(folder / 'plain.webp', quality=82, method=6)
