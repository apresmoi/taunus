"""Makes a picture into a texture that graphics cards read as it is, with all its smaller copies.

Usage: python tools/texture.py picture.webp texture.bc7

It takes a quarter of the memory that the plain picture would. Its alpha says how sure each colour is, so in the smaller
copies the sure ones count for more. web/src/viewer/car/photos.ts puts it on the car.
"""
import sys
from pathlib import Path

import etcpak
import numpy as np
from PIL import Image


def compress(picture, target):
    pixels = np.asarray(Image.open(picture).convert("RGBA")).astype(np.float32)
    light, sure = (pixels[..., :3] / 255) ** 2.2, pixels[..., 3:] / 255
    pieces = []
    while True:
        level = np.concatenate([light ** (1 / 2.2), sure], axis=2)
        side = max(4, level.shape[0])
        level = np.pad(level, ((0, side - level.shape[0]), (0, side - level.shape[1]), (0, 0)), mode="edge")
        pieces.append(etcpak.compress_bc7((level * 255 + .5).astype(np.uint8).tobytes(), side, side))
        if light.shape[0] == 1:
            break
        weight = sure + 1e-3
        four = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).sum((1, 3))
        light, sure = four(light * weight) / four(weight), four(sure) / 4
    Path(target).write_bytes(b"".join(pieces))


if __name__ == "__main__":
    compress(*sys.argv[1:3])
