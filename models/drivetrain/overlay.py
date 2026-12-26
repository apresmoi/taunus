"""Lays the model over the photos taken from underneath, through their cameras (../photos.py).

Usage: overlay.py [photo ...]     for example overlay.py 162549 162608; writes checks/overlay-<photo>.jpg:
the photo, and below it the same photo with the outlines of the model's parts.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import look
import view

HERE = Path(__file__).resolve().parent


def _shared_photos():
    """../photos.py reads the body's measurements.py: a module with the same name as the one in this folder."""
    own, before = sys.modules.pop("measurements", None), list(sys.path)
    sys.path.insert(0, str(HERE.parent))
    import photos
    sys.path[:] = before
    del sys.modules["measurements"]
    if own:
        sys.modules["measurements"] = own
    return photos


photos = _shared_photos()
PHOTOS = ["162540", "162542", "162544", "162546", "162549", "162552", "162556", "162559", "162602", "162608", "162611", "162614"]
HIDDEN = ("handbrake-lever", "gear-", "clutch", "input", "main-shaft", "layshaft", "synchro", "baulk", "selector", "fifth-cone")


class Camera:
    """The camera of a photo, for view.draw(). Works in the car's frame, metres."""

    def __init__(self, name, scale):
        self.photo, self.scale = photos.Photo(name), scale
        self.size, self.place = (round(self.photo.width * scale), round(self.photo.height * scale)), self.photo.position

    def __call__(self, points):
        pixels, depth = self.photo.project(points)
        return np.c_[pixels * self.scale, np.where(depth < .03, -1, depth)]

    def ways(self, points):
        d = self.place - points
        return d / np.linalg.norm(d, axis=1, keepdims=True)


def overlay(name, scale=.9, brighten=.6, crop=None):
    """crop: left, top, right, bottom in pixels of the photo at `scale`."""
    camera = Camera(name, scale)
    photo = np.asarray(camera.photo.picture(scale))
    _, seen, lines = view.draw(look.load(without=HIDDEN), camera, smooth=1)
    bright = 255 * (photo / 255) ** brighten
    mixed = bright.copy()
    thick = lines > 0
    thick = thick | np.roll(thick, 1, 0) | np.roll(thick, 1, 1)
    mixed[seen > 0] = mixed[seen > 0] * .85 + np.array([20, 60, 110]) * .15
    mixed[thick] = mixed[thick] * .15 + np.array([80, 255, 160]) * .85
    both = (bright, mixed) if crop is None else (a[crop[1]:crop[3], crop[0]:crop[2]] for a in (bright, mixed))
    return np.clip(np.vstack(list(both)), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    (HERE / "checks").mkdir(exist_ok=True)
    for name in sys.argv[1:] or PHOTOS:
        out = Image.fromarray(overlay(name))
        out.resize((out.width * 2 // 3, out.height * 2 // 3), Image.LANCZOS).save(HERE / "checks" / f"overlay-{name}.jpg", quality=88)
        print(HERE / "checks" / f"overlay-{name}.jpg")
