"""Cameras of my own solution, in pixels of the original photo as the sensor stored it (4000 x 1868), lens distortion included.

`uv` always means raw pixels; upright(uv) gives those of the photo turned upright, as view.py shows them.
Lengths are millimetres in whichever frame the camera file is in.
"""
import json
from functools import lru_cache
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import MORE_PHOTOS, ORIGINALS
import numpy as np
import cv2
from PIL import Image
from lensmodel import radial, flat, upgrade

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
W, H = 4000, 1868


def photo(time):
    """The original picture, by its time of day."""
    return next(p for p in (ORIGINALS / f'1224_{time}.jpg', MORE_PHOTOS / f'20261224_{time}.jpg') if p.exists())


@lru_cache(None)
def orientation(time):
    return Image.open(photo(time)).getexif().get(274, 1)


def to_upright(time, uv):
    u, v = np.moveaxis(np.asarray(uv, float), -1, 0)
    o = orientation(time)
    return np.stack({1: (u, v), 3: (W - u, H - v), 6: (H - v, u), 8: (v, W - u)}[o], -1)


def to_raw(time, uv):
    u, v = np.moveaxis(np.asarray(uv, float), -1, 0)
    o = orientation(time)
    return np.stack({1: (u, v), 3: (W - u, H - v), 6: (v, H - u), 8: (W - v, u)}[o], -1)


@lru_cache(24)
def gray(time):
    return cv2.imread(str(photo(time)), cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION).astype(np.float32)


@lru_cache(10)
def colour(time):
    return cv2.imread(str(photo(time)), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)


class Cam:
    """R: world to camera (x right, y down, z forward in the raw photo), C: centre, f, c, lens (lensmodel.py), main lens or not, focus."""

    def __init__(self, R, C, f, c, lens, main=True, focus=0., spin=None, slide=None):
        self.R, self.C, self.f, self.c, self.lens, self.main, self.focus = np.asarray(R, float), np.asarray(C, float), float(f), np.asarray(c, float), upgrade(lens), float(bool(main)), float(focus)
        self.spin = np.zeros(3) if spin is None else np.asarray(spin, float); self.slide = np.zeros(3) if slide is None else np.asarray(slide, float); self.moves = bool(np.any(self.spin) or np.any(self.slide))

    def _turn(self, when):
        """The small turn the camera had made when it read these rows."""
        w = self.spin * np.asarray(when)[..., None]; o = np.zeros(w.shape[:-1])
        return np.eye(3) + np.stack([np.stack([o, -w[..., 2], w[..., 1]], -1), np.stack([w[..., 2], o, -w[..., 0]], -1), np.stack([-w[..., 1], w[..., 0], o], -1)], -2)

    def origin(self, uv):
        """Where the camera was when it read the rows of these pixels."""
        return self.C + self.slide * (np.asarray(uv, float)[..., 1] / H - .5)[..., None]

    def _place(self, c):
        z = c[..., 2]
        safe = np.where(np.abs(z) < 1e-9, 1e-9, z)
        x, y = c[..., 0] / safe, c[..., 1] / safe; r2 = x * x + y * y; out = r2 > .82        # past the picture's corners the lens curve means nothing
        d = np.where(out, 5., radial(self.lens, self.focus, self.main, np.minimum(r2, .82))[0])
        return np.stack([self.f * x * d + self.c[0], self.f * self.lens[7] * y * d + self.c[1]], -1), z

    def project(self, X, depth=False):
        d = np.asarray(X, float) - self.C
        uv, z = self._place(d @ self.R.T)
        if self.moves:
            for _ in range(2):                                 # the row tells when, and when tells the row
                when = np.clip(uv[..., 1] / H - .5, -.6, .6); c = (d - self.slide * when[..., None]) @ self.R.T
                uv, z = self._place(np.einsum('...ij,...j->...i', self._turn(when), c))
        return (uv, z) if depth else uv

    def ray(self, uv):
        uv = np.asarray(uv, float)
        x, y = flat(self.lens, self.focus, self.main, (uv[..., 0] - self.c[0]) / self.f, (uv[..., 1] - self.c[1]) / (self.f * self.lens[7]))
        w = np.stack([x, y, np.ones_like(x)], -1)
        if self.moves: w = np.einsum('...ji,...j->...i', self._turn(uv[..., 1] / H - .5), w)
        w = w @ self.R
        return w / np.linalg.norm(w, axis=-1, keepdims=True)


def load(path=HERE / 'cameras/all.npz'):
    z = np.load(path)
    return {str(t): Cam(z['R'][i], z['C'][i], z['f'][i], z['c'][i], z['lens'], z['main'][i], z['focus'][i], z['spin'][i], z['slide'][i]) for i, t in enumerate(z['names'])}


def meet(cams, uv, robust=True, sigma=None):
    """Place that raw pixels {time: (u, v)} show, with the miss in pixels of each photo."""
    from scipy.optimize import least_squares
    ts = list(uv)
    A, b = np.zeros((3, 3)), np.zeros(3)
    for t in ts:
        w = cams[t].ray(np.array(uv[t], float))
        M = np.eye(3) - np.outer(w, w)
        A += M; b += M @ cams[t].origin(np.array(uv[t], float))
    X = np.linalg.solve(A, b)
    s = [1.0 if sigma is None else sigma.get(t, 1.0) for t in ts]
    f = lambda p: np.concatenate([(cams[t].project(p) - uv[t]) / k for t, k in zip(ts, s)])
    r = least_squares(f, X, loss='soft_l1' if robust else 'linear', f_scale=1.5, x_scale=1.0)
    J = r.jac
    cov = np.linalg.pinv(J.T @ J)
    return r.x, {t: float(np.linalg.norm(cams[t].project(r.x) - uv[t])) for t in ts}, np.sqrt(np.diag(cov))
