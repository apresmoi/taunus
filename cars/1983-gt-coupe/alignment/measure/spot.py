"""Grey values of the original photos at any place between the pixels."""
from functools import lru_cache
import cv2
import numpy as np
from cam import photo


@lru_cache(70)
def image(time, level=0):
    if level == 0:
        return cv2.imread(str(photo(time)), cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION)
    return cv2.pyrDown(image(time, level - 1))


def sample(time, uv, level=0):
    """Grey values at raw pixels, bilinear; NaN outside."""
    im = image(time, level); s = 2 ** level
    x, y = uv[..., 0] / s - .5, uv[..., 1] / s - .5          # pixel centres at .5, as in the solution
    h, w = im.shape
    out = (x < 0) | (y < 0) | (x > w - 1.001) | (y > h - 1.001) | ~np.isfinite(x + y)
    x, y = np.where(out, 0, x), np.where(out, 0, y)
    i, j = x.astype(int), y.astype(int); a, b = x - i, y - j
    v = im[j, i] * (1 - a) * (1 - b) + im[j, i + 1] * a * (1 - b) + im[j + 1, i] * (1 - a) * b + im[j + 1, i + 1] * a * b
    return np.where(out, np.nan, v)
