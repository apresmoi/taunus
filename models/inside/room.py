"""The room that the parts have to fit into: the skin of the bodywork, and the planes on which the parts of the dashboard and the
console lie. Millimetres, in the car's axes."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

import measurements as M
from shapes import Frame, unit

BODY_FOLDER = Path(__file__).resolve().parent.parent / "body"


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, BODY_FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BODY = _load("measurements", "body_measurements")
_mine = sys.modules["measurements"]
sys.modules["measurements"] = BODY                               # the shell reads the body's own measurements
SHELL = _load("shell", "body_shell")
sys.modules["measurements"] = _mine


def skin_x(z, y):
    """Half width of the car's skin at this height and place along the car."""
    z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
    return SHELL.from_side(z / 1000, y / 1000)[..., 0] * 1000


class Plane(Frame):
    """A flat face looking towards the seats: u runs to the passenger's side as the driver sees it, v up the face, w towards
    the seats. Its origin lies in the middle of the car at the height given."""

    def __init__(self, normal, distance, height):
        n = unit(normal)
        super().__init__((0, height, (distance - n[1] * height) / n[2]), y=(0, 1, 0), z=n)

    def uv(self, x, y):
        """Where a place on the face lies, given as the car's x and y."""
        n = self.axes[:, 2]
        z = (n @ self.origin - n[0] * x - n[1] * y) / n[2]
        return tuple(self.local((x, y, z))[:2])

    def outline(self, points):
        return [self.uv(x, y) for x, y in points]


DASH = Plane(*M.DASH_PLANE)
FACE = Plane(*M.FACE_PLANE)
CONSOLE = Plane(*M.CONSOLE_PLANE)
