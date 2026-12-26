"""Draws the built group: assembled, exploded, with the engine, and laid over the photos through their solved cameras.

Usage: ../../../../tools/heavy ~/.venvs/taunus-accessories/bin/python views.py [--photos 161549,151105]

Pictures go into renders/. Needs opencv for the lens correction of the photos (opencv-python-headless).
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation
from trimesh.ray.ray_pyembree import RayMeshIntersector

import measurements as M

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
OUT = HERE / "renders"
TWINS = ("crankshaft-pulley", "pulley-bolt", "distributor", "oil-filter")     # simple versions in engine.glb of parts of this group
PHOTOS = ("161549", "161622", "151105", "161630", "161658", "162003", "162006", "162016", "162022", "151118", "161615", "161812", "161934", "161758")


class Scene:
    def __init__(self):
        self.points, self.faces, self.colours, self.part, self.names = [], [], [], [], []

    def add(self, path, shift=None, skip=()):
        scene, n = trimesh.load(path, process=False), sum(map(len, self.points))
        for node in scene.graph.nodes_geometry:
            if node in skip:
                continue
            place, geometry = scene.graph[node]
            mesh = scene.geometry[geometry]
            points = trimesh.transform_points(mesh.vertices, place) + (shift(node) if shift else 0)
            colour = np.array(mesh.visual.material.baseColorFactor[:3], float)
            colour = (colour / 255 if colour.max() > 1 else colour) ** (1 / 2.2) * 255
            self.points.append(points)
            self.faces.append(np.asarray(mesh.faces) + n)
            self.colours.append(np.tile(colour, (len(mesh.faces), 1)))
            self.part.append(np.full(len(mesh.faces), len(self.names)))
            self.names.append(node)
            n += len(points)
        return self

    def ready(self):
        self.p, self.f, self.c, self.i = (np.concatenate(a) for a in (self.points, self.faces, self.colours, self.part))
        t = self.p[self.f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        self.rays = RayMeshIntersector(trimesh.Trimesh(self.p, self.f, process=False))
        return self

    def cast(self, start, way):
        """Colour, part and distance for every ray."""
        hit = self.rays.intersects_first(start, way)
        k = hit >= 0
        image, part, far = np.full((len(start), 3), 246.0), np.full(len(start), -1), np.full(len(start), np.inf)
        n = self.n[hit[k]]
        far[k] = ((self.p[self.f[hit[k], 0]] - start[k]) * n).sum(1) / np.where(np.abs((way[k] * n).sum(1)) < 1e-9, 1e-9, (way[k] * n).sum(1))
        n = np.where((n * way[k]).sum(1, keepdims=True) > 0, -n, n)
        light = np.array([.35, .85, .4]) / np.linalg.norm([.35, .85, .4])
        shade = .36 + .5 * np.clip(n @ light, 0, 1) + .24 * np.clip(-(n * way[k]).sum(1), 0, 1)
        image[k], part[k] = np.clip(self.c[hit[k]] * shade[:, None], 0, 255), self.i[hit[k]]
        return image, part, far


def outlines(part):
    edge = np.zeros(part.shape, bool)
    edge[:, 1:] |= part[:, 1:] != part[:, :-1]
    edge[1:] |= part[1:] != part[:-1]
    return edge


def from_afar(scene, side, up=(0, 1, 0), width=1800):
    """Parallel view from a direction."""
    d = np.array(side, float) / np.linalg.norm(side)
    right = np.cross(up, d) / np.linalg.norm(np.cross(up, d))
    top = np.cross(d, right)
    a, b, c = scene.p @ right, scene.p @ top, scene.p @ d
    size = (np.ptp(a) * 1.04) / width
    height = int(np.ptp(b) * 1.04 / size)
    s = 2                                                        # drawn at double size, then averaged
    x = (np.arange(width * s) + .5) / s * size + a.min() - np.ptp(a) * .02
    y = b.max() + np.ptp(b) * .02 - (np.arange(height * s) + .5) / s * size
    x, y = np.meshgrid(x, y)
    start = (x[..., None] * right + y[..., None] * top + (c.max() + 1) * d).reshape(-1, 3)
    image, part, _ = scene.cast(start, np.broadcast_to(-d, start.shape))
    image = image.reshape(height * s, width * s, 3)
    image[outlines(part.reshape(height * s, width * s))] *= .3
    return Image.fromarray(image.astype(np.uint8)).resize((width, height), Image.LANCZOS)


def photo(time):
    """A photo with its camera, from models/photos.py. Those from underneath get the correction that fits the engine, 162003 a camera of its own."""
    sys.path.insert(0, str(HERE.parent))
    sys.modules.pop("measurements", None)
    import photos
    sys.modules["measurements"] = M
    if time == "162003":
        shot = photos.Photo(M.CAMERA_162003["like"])
        shot.time, shot.position, shot.rotation = time, np.array(M.CAMERA_162003["position"]), np.array(M.CAMERA_162003["rotation"])
        return shot
    shot = photos.Photo(time)
    if "161857" <= time <= "161943":
        turn = Rotation.from_rotvec(M.UNDERSIDE["turn"], degrees=True).as_matrix()
        shot.position, shot.rotation = turn @ shot.position + M.UNDERSIDE["shift"], turn @ shot.rotation
    return shot


def rays(shot, width):
    """One ray per pixel of the photo drawn `width` wide."""
    x, y = np.meshgrid(np.arange(width) + .5, np.arange(round(shot.height * width / shot.width)) + .5)
    start, way = shot.ray(np.column_stack([x.ravel(), y.ravel()]) * shot.width / width)
    return np.broadcast_to(start, way.shape), way, x.shape


def over_photo(scene, time, long=1500, strength=.5):
    shot = photo(time)
    width = round(long * shot.width / max(shot.width, shot.height))
    start, way, shape = rays(shot, width)
    image, part, _ = scene.cast(start, way)
    base = np.asarray(shot.picture().resize(shape[::-1], Image.LANCZOS)).astype(float).reshape(-1, 3)
    out = np.where((part >= 0)[:, None], base * (1 - strength) + image * strength, base).reshape(*shape, 3)
    out[outlines(part.reshape(shape))] = (255, 235, 0)
    return Image.fromarray(out.astype(np.uint8))


def save(image, name, title=""):
    if title:
        ImageDraw.Draw(image).text((14, 10), title, fill=(200, 30, 30), font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26))
    image.save(OUT / f"{name}.jpg", quality=88)
    print(OUT / f"{name}.jpg", image.size, flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    model, engine = HERE / "accessories.glb", HERE.parent / "engine/engine.glb"
    group = Scene().add(model).ready()
    chosen = sys.argv[sys.argv.index("--photos") + 1].split(",") if "--photos" in sys.argv else None
    if not chosen:
        for name, side in (("assembled-front", (-.55, .5, .8)), ("assembled-driver", (.8, .45, .35)), ("assembled-top", (0, 1, .02))):
            save(from_afar(group, side), name)
        about = json.loads((HERE / "accessories.json").read_text())["parts"]
        apart = Scene().add(model, lambda node: np.array(about[node]["explode"])).ready()
        for name, side in (("exploded-front", (-.55, .5, .8)), ("exploded-driver", (.8, .45, .5))):
            save(from_afar(apart, side, width=2200), name)
        if engine.exists():
            both = Scene().add(model).add(engine, skip=TWINS).ready()
            for name, side in (("with-engine-battery-side", (-.8, .45, .5)), ("with-engine-driver-side", (.8, .4, .5))):
                save(from_afar(both, side), name)
    for time in chosen or PHOTOS:
        save(over_photo(group, time), f"over-{time}", time)


if __name__ == "__main__":
    main()
