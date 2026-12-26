"""Pictures of the finished engine, written to pictures/: assembled, cut open, exploded, and placed in the owner's photos.

Usage: python pictures.py [name ...]   (after build_engine.py, whose engine.glb it draws; without names it draws them all)
"""
import json
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import PUBLISHED

import numpy as np
from PIL import Image

import kinematics as K
import motion
import parts
from measure_scan import cameras
from place_engine import place
from render import View, draw
from sizes import HERE

sys.path.insert(0, str(HERE.parent))
import frame  # noqa: E402

FOLDER, PRIVATE = HERE / "pictures", PUBLISHED / "private"


def load():
    """The meshes of engine.glb by name: points in millimetres and triangles."""
    data = (HERE / "engine.glb").read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    document, blob = json.loads(data[20:20 + size]), memoryview(data)[28 + size:]

    def read(i):
        accessor = document["accessors"][i]
        view, kind = document["bufferViews"][accessor["bufferView"]], {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[accessor["componentType"]]
        return np.frombuffer(blob[view["byteOffset"]:view["byteOffset"] + view["byteLength"]], kind)

    found = {}
    for mesh in document["meshes"]:
        what = mesh["primitives"][0]
        found[mesh["name"]] = read(what["attributes"]["POSITION"]).reshape(-1, 3).astype(float) * 1000, read(what["indices"]).reshape(-1, 3).astype(int)
    return found


def scene(meshes, angle=0, apart=0.0, without=(), only=None):
    """All parts as meshes in the engine's frame."""
    found = []
    for part in parts.PARTS:
        if any(part.key.startswith(w) for w in without) or only and not any(part.key.startswith(o) for o in only):
            continue
        points, faces = meshes[part.shape][:2]
        if part.key == "timing-belt":
            points = K.run_belt(points, angle)
        turn, at, stretch = motion.placed(part, angle)
        found.append((turn.apply(points * stretch) + at + apart * np.array(part.apart, float), faces, parts.COLOURS[part.material]))
    return found


def orbit(centre, distance, across, up, field=26, size=(1200, 1000)):
    """A view from a direction: degrees from straight ahead of the engine towards the driver's side, and degrees up."""
    a, e = np.radians([across, up])
    return View(np.asarray(centre) + distance * np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]), centre, field, size)


def save(name, picture):
    FOLDER.mkdir(exist_ok=True)
    Image.fromarray(picture).save(FOLDER / f"{name}.jpg", quality=90)
    print("drew", FOLDER / f"{name}.jpg")


def assembled(meshes):
    middle = (15, 135, 20)
    save("assembled-battery-side", draw(scene(meshes), orbit(middle, 1850, -52, 20)))
    save("assembled-carburettor-side", draw(scene(meshes), orbit(middle, 1850, 48, 20)))
    save("timing-drive", draw(scene(meshes, without=("timing-cover", "crankshaft-pulley", "pulley-bolt", "belt-guide-front")), orbit((55, 175, 200), 1500, 6, 5, 24, (900, 1100))))


def cut_open(meshes):
    hidden = ("distributor", "oil-filter")
    # lengthwise through the cylinders, seen from the battery side
    save("cut-lengthwise", draw(scene(meshes, 40), orbit((0, 130, 15), 2050, -78, 8, 24, (1300, 1000)), section=((0, 0, 0), (-1, 0, 0))))
    # across cylinder 1 at its intake valve, seen from the front
    z = K.valve_z(1, "intake")
    save("cut-across-intake", draw(scene(meshes, 430, without=hidden), orbit((10, 150, z), 1500, 4, 4, 22, (900, 1100)), section=((0, 0, z), (0, 0, 1))))
    z = K.valve_z(1, "exhaust")
    save("cut-across-exhaust", draw(scene(meshes, 252, without=hidden), orbit((10, 150, z), 1500, 4, 4, 22, (900, 1100)), section=((0, 0, z), (0, 0, 1))))


def inside(meshes):
    moving = ("crankshaft", "piston", "connecting", "rod-", "compression", "oil-ring", "camshaft", "auxiliary-shaft", "valve-in", "valve-ex", "valve-spring", "cam-", "lash", "timing-belt", "tensioner", "belt-",
              "flywheel", "ring-gear", "distributor-gear", "oil-pump", "spark")
    still = ("timing-cover", "camshaft-plate", "camshaft-seal", "auxiliary-shaft-cover", "auxiliary-shaft-seal", "auxiliary-shaft-plate", "crankshaft-pulley")
    save("moving-parts", draw(scene(meshes, 60, without=still, only=moving), orbit((20, 160, 10), 1750, -48, 22, 25)))


def exploded(meshes):
    save("exploded", draw(scene(meshes, apart=1.0), orbit((40, 335, 60), 5200, -50, 14, 18, (1300, 1700)), shade=16))
    top = ("cylinder-head", "cam", "valve-in", "valve-ex", "valve-k", "valve-s", "lash", "head-")
    save("exploded-valve-gear", draw(scene(meshes, apart=1.0, only=top, without=("camshaft-sprocket",)), orbit((0, 795, 0), 2600, -50, 24, 17, (1200, 1000)), shade=16))


def in_the_photos(meshes):
    """The engine drawn with the solved cameras of a few photos, half transparent over them."""
    origin, axes, *_ = place()
    seen = cameras()
    plain = [(origin + p @ axes.T / 1000, f, c) for p, f, c in scene(meshes)]
    for name in ("161553", "151120", "162035", "151105", "161957"):
        camera = seen[name]
        photo = np.asarray(Image.open(PRIVATE / "photos/large" / camera.file).convert("RGB"))
        height, width = photo.shape[:2]
        right, up, back = camera.turn.T
        view = View.like(camera.position, [right, up, -back], camera.focal, (width, height))
        blank = (255, 0, 255)
        picture = draw(plain, view, background=blank, shade=10, reach=.05).astype(float)
        there = (abs(picture - blank).sum(-1, keepdims=True) > 20) * .62
        both = [photo, (photo * (1 - there) + picture * there).astype(np.uint8)]
        save(f"photo-{name}", np.concatenate(both, axis=0 if width > height else 1))


def in_the_scan(meshes):
    """The scan of the engine bay, cut lengthwise along the engine, with the model inside."""
    import trimesh
    bay = trimesh.load(PRIVATE / "scan/engine-bay.glb", force="mesh", process=False)
    texture = np.asarray(bay.visual.material.baseColorTexture.convert("RGB"))
    middle = bay.visual.uv[bay.faces].mean(1)
    h, w = texture.shape[:2]
    colours = texture[np.clip(((1 - middle[:, 1]) * h).astype(int), 0, h - 1), np.clip((middle[:, 0] * w).astype(int), 0, w - 1)]
    origin, axes, *_ = place()
    points = (frame.scan_to_car(bay.vertices) - origin) @ axes * 1000
    front = points[bay.faces].mean(1)
    keep = (front[:, 0] > -30) | (front[:, 1] < -60)  # open on the battery side
    view = orbit((40, 200, 20), 2600, -62, 30, 26, (1300, 1000))
    save("in-the-scan-open", draw([(points, bay.faces[keep], colours[keep]), *scene(meshes)], view, shade=10, reach=60))


DRAWINGS = (assembled, cut_open, inside, exploded, in_the_photos, in_the_scan)


def main(meshes, names=()):
    for make in DRAWINGS:
        if not names or make.__name__ in names:
            make(meshes)


if __name__ == "__main__":
    main(load(), sys.argv[1:])
