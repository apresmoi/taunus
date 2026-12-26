"""Pixels that the modelling agents used (upright photo without lens distortion, `width` on the long side) as raw pixels of the original."""
import numpy as np
from cam import orientation, W, H
LENS = np.array([[2176.3, 0, 1600], [0, 2172.2, 747], [0, 0, 1]]); D = (.0535, -.0583, .0009, .0045)
FOCAL = {}                                         # focal length used for the flat copy, at 3131 wide
def to_raw_old(time, uv, width=3131, focal=2174.3, zoomed=False):
    uv = np.atleast_2d(np.asarray(uv, float)) * 3131 / width; o = orientation(time)
    w, h = 3131, 1464
    u, v = uv.T
    x, y = {1: (u, v), 3: (w - u, h - v), 6: (v, h - u), 8: (w - v, u)}[o]      # flat photo as the sensor saw it
    x, y = (x - w / 2) / focal, (y - h / 2) / focal
    if zoomed:
        f = focal * 4000 / 3131; return np.stack([x * f + 2000, y * f + 934], 1)
    r2 = x * x + y * y; k1, k2, p1, p2 = D; d = 1 + r2 * (k1 + r2 * k2)
    a, b = x * d + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * d + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    return np.stack([(LENS[0, 0] * a + LENS[0, 2]) * 1.25, (LENS[1, 1] * b + LENS[1, 2]) * 1.25], 1)
