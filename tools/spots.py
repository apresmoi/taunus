"""Find the places in 3D that spots in the photos belong to.

Usage: python tools/spots.py            adds "spot" and "place" to docs/inspection/*.json
       python tools/spots.py <time> <x> <y>        prints both for one spot in one photo

"spot" is on the scan of the engine bay, in its own coordinates, for photos of the engine. A finding
can carry its spot in "at", where the scan lacks the thing itself. "place" is in the car's frame
(models/FORMAT.md); "about" is one that somebody has set by eye, where the photos can't say it. For the rest of the car there are two ways: where the line of sight meets the
models of the parts, which works outside and underneath, and where the lines from two photos cross,
which also works in the cabin. A place outside of the car is thrown away.
x and y are shares of the upright photo's width and height.
"""
import json
import sys
from functools import cache
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
from trimesh.ray.ray_pyembree import RayMeshIntersector

from places import PRIVATE, PUBLISHED

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project / "models"))
from frame import level_to_car, scan_to_car  # noqa: E402

TURNED = {1: 0, 3: 180, 6: 90, 8: -90}  # degrees by which an upright photo is turned against the sensor
CLOSE = 0.12  # metres that the lines from two photos may miss each other by
AGREE = 0.3  # metres between the places that two photos point at on the models
CAR = np.array([[-0.95, 0, -2.35], [0.95, 1.4, 2.2]])  # its size, in its own frame


@cache
def cameras(file):
    return {camera["file"][9:15]: camera for camera in json.loads((PRIVATE / file).read_text())}


@cache
def rays(kind):
    if kind == "scan":
        return RayMeshIntersector(trimesh.load(PRIVATE / "scan/engine-bay.glb", force="mesh", process=False))
    files = sorted((PUBLISHED / "models").glob("*.glb"))
    if not files:
        return None
    return RayMeshIntersector(trimesh.util.concatenate([trimesh.load(file, force="mesh", process=False) for file in files]))


def line_of_sight(camera, x, y):
    """Where a photo was taken from, and the direction of a spot in it."""
    turn = TURNED[camera["exifOrientation"]]
    width, height = camera["width"], camera["height"]
    if abs(turn) == 90:
        width, height = height, width
    direction = np.array([(x - 0.5) * width, (0.5 - y) * height, -camera["focalPx"]])
    upright = Rotation.from_quat(camera["quaternion"]) * Rotation.from_euler("z", turn, degrees=True)
    return np.array(camera["position"]), upright.apply(direction / np.linalg.norm(direction))


def first_hit(mesh, origin, direction):
    if mesh is None:
        return None
    points, _, _ = mesh.intersects_location([origin], [direction], multiple_hits=False)
    return points[0] if len(points) else None


def on_scan(photo):
    camera = cameras("scan/cameras.json").get(photo["time"])
    return first_hit(rays("scan"), *line_of_sight(camera, photo["x"], photo["y"])) if camera else None


def crossing(lines):
    """The point closest to the first two lines of sight, if they nearly meet in front of both cameras."""
    if len(lines) < 2:
        return None
    (p, u), (q, v) = lines[:2]
    s, t = np.linalg.lstsq(np.stack([u, -v], 1), q - p, rcond=None)[0]
    a, b = p + s * u, q + t * v
    return (a + b) / 2 if s > 0 and t > 0 and np.linalg.norm(a - b) < CLOSE else None


def on_car(photos, area):
    lines = []
    for photo in photos:
        camera = cameras("photos/cameras.json").get(photo["time"])
        if camera:
            origin, direction = line_of_sight(camera, photo["x"], photo["y"])
            start, end = level_to_car([origin, origin + direction])
            lines.append((start, (end - start) / np.linalg.norm(end - start)))
    hits = [] if area == "inside" else [hit for hit in (first_hit(rays("car"), *line) for line in lines[:2]) if hit is not None]
    if area == "underneath" and len(hits) > 1 and np.linalg.norm(hits[0] - hits[1]) > AGREE:
        hits = []  # something in front of it is in the way in one of them
    place = hits[0] if hits else crossing(lines)
    return place if place is not None and (CAR[0] < place).all() and (place < CAR[1]).all() else None


def locate(photos, at=None, area=None):
    """The entries "spot" and "place" for something seen in these photos, as far as they can be found."""
    found = {}
    spot = np.array(at) if at else next((s for s in map(on_scan, photos) if s is not None), None)
    place = scan_to_car([spot])[0] if spot is not None else on_car(photos, area)
    if spot is not None:
        found["spot"] = spot.round(4).tolist()
    if place is not None:
        found["place"] = place.round(3).tolist()
    return found


if __name__ == "__main__":
    if len(sys.argv) == 4:
        time, x, y = sys.argv[1:]
        print(locate([{"time": time, "x": float(x), "y": float(y)}]))
        sys.exit()
    for file in sorted((project / "docs/inspection").glob("*.json")):
        inspection = json.loads(file.read_text())
        for finding in inspection["findings"]:
            if "photos" not in finding:  # heard in a recording, so somebody has given its place
                continue
            for name in ("spot", "place"):
                finding.pop(name, None)
            # The engine bay's inspection gives no area. What the scan doesn't show was seen from below.
            finding.update(locate(finding["photos"], finding.get("at"), finding.get("area", "underneath")))
            if "about" in finding:
                finding["place"] = finding["about"]
            print(f"{file.stem}: {finding['title']}:", finding.get("place", "not found"))
        file.write_text(json.dumps(inspection, indent=1, ensure_ascii=False) + "\n")
