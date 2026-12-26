"""Converts between the car's frame (see FORMAT.md) and the coordinates of the scan and the photos.

  scan   the website's scan/ and noise/: engine-bay.glb, cameras.json, parts.json, mics.json
  level  its photos/cameras.json and cabin/: the scan's coordinates, turned so that the road is level
  car    metres, origin on the road midway between the wheels

Every function takes and returns an array of points with shape (n, 3). Needs numpy and scipy.
"""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "tools"))
from places import PUBLISHED

import numpy as np
from scipy.spatial.transform import Rotation

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / "body"))
from measurements import PLACE_SHIFT, PLACE_TURN, UNIT  # noqa: E402

_place = Rotation.from_rotvec(PLACE_TURN, degrees=True)
_level = Rotation.from_quat(json.loads((PUBLISHED / "private/photos/level.json").read_text())["rotation"])


def level_to_car(points):
    return _place.inv().apply(np.asarray(points) - PLACE_SHIFT) * UNIT


def car_to_level(points):
    return _place.apply(np.asarray(points) / UNIT) + PLACE_SHIFT


def scan_to_car(points):
    return level_to_car(_level.apply(points))


def car_to_scan(points):
    return _level.inv().apply(car_to_level(points))


if __name__ == "__main__":
    there = np.random.default_rng(0).normal(size=(5, 3))
    assert np.allclose(car_to_scan(scan_to_car(there)), there)
    parts = json.loads((PUBLISHED / "private/scan/parts.json").read_text())
    for part, spot in zip(parts, scan_to_car([p["center"] for p in parts])):
        print(f"{part['name']:32}", spot.round(3))
