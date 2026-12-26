"""Draws the built group: assembled, taken apart, in its places, and laid over the photos through their solved cameras.

Usage: ../../../../tools/heavy ~/.venvs/taunus-accessories/bin/python views.py [--photos 162322,162255] [--only photos|apart|assembled|details|car]

Pictures go into renders/. In the overlays the model is mixed half and half with the photo; its outlines are yellow, folds within a part blue.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from photos import Photo  # noqa: E402

OUT = HERE / "renders"
PHOTOS = {   # photo: part of it to show (x0, y0, x1, y1), pixels
    "162322": (0, 300, 1464, 3131), "162335": (200, 1050, 1464, 2650), "162255": (0, 600, 1464, 2500), "162257": (0, 700, 1464, 2900), "162302": (0, 700, 1464, 3131), "162330": (0, 500, 1464, 2400), "162342": (0, 0, 1464, 2900),
    "162310": (0, 100, 1464, 3131), "162312": (0, 900, 1464, 3131), "162314": (0, 700, 1464, 3131), "162316": (0, 1000, 1464, 3131), "162353": (0, 0, 1464, 3131), "162413": (0, 600, 1464, 2900), "162408": (0, 300, 1464, 2700),
    "162435": (0, 0, 3131, 1464), "162439": (0, 0, 3131, 1464), "162453": (0, 0, 3131, 1464), "162520": (700, 0, 2100, 700),
}
SHUT_DOOR = ("door-trim-right", "door-rail-right", "door-armrest-right", "door-inside-handle-right", "window-crank-right", "window-crank-knob-right", "door-speaker-right", "window-winder-right", "window-channels-right",
             "door-latch-right", "door-lock-barrel-right")              # the passenger's door stood open while the photos were taken


class Scene:
    def __init__(self, path=HERE / "inside.glb", shift=None, skip=(), only=None, beside=()):
        """beside: further models, as (path, a function that says which of their nodes to take)."""
        points, faces, colours, part, clear, n = [], [], [], [], [], 0
        self.names = []
        wanted = [(path, lambda node: node not in skip and not (only and not only(node))), *beside]
        scenes = [(trimesh.load(p, process=False), take) for p, take in wanted]
        for scene, node in [(scene, node) for scene, take in scenes for node in scene.graph.nodes_geometry if take(node)]:
            place, geometry = scene.graph[node]
            mesh = scene.geometry[geometry]
            p = trimesh.transform_points(mesh.vertices, place) + (shift(node) if shift else 0)
            colour = np.array(mesh.visual.material.baseColorFactor, float)
            colour = colour / 255 if colour.max() > 1 else colour
            points.append(p); faces.append(np.asarray(mesh.faces) + n)
            colours.append(np.tile(255 * colour[:3] ** (1 / 2.2), (len(mesh.faces), 1)))
            part.append(np.full(len(mesh.faces), len(self.names)))
            clear.append(np.full(len(mesh.faces), colour[3] < 1))
            self.names.append(node)
            n += len(p)
        self.p, self.f, self.c, self.i, self.clear = np.vstack(points), np.vstack(faces), np.vstack(colours), np.concatenate(part), np.concatenate(clear)
        t = self.p[self.f]
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.n = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-15)
        self.solid = np.flatnonzero(~self.clear)
        self.rays = RayMeshIntersector(trimesh.Trimesh(self.p, self.f[self.solid], process=False))

    def cast(self, start, way, ground=np.nan):
        hit = self.rays.intersects_first(start, way)
        k = hit >= 0
        h = self.solid[hit[k]]
        image, part, depth = np.full((len(start), 3), ground, float), np.full(len(start), -1), np.full(len(start), np.inf)
        n, d = self.n[h], way[k]
        n = np.where((n * d).sum(1, keepdims=True) > 0, -n, n)
        light = np.array([.3, .85, -.45]) / np.linalg.norm([.3, .85, -.45])
        shade = .50 + .55 * np.clip(n @ light, 0, 1) + .32 * np.clip(-(n * d).sum(1), 0, 1)
        image[k], part[k] = np.clip(self.c[h] * shade[:, None], 0, 255), self.i[h]
        depth[k] = ((self.p[self.f[h, 0]] - start[k]) * self.n[h]).sum(1) / ((d * self.n[h]).sum(1) + 1e-12)
        return image, part, depth


def lines(part, depth, fold=.012):
    """Outlines between parts, and folds within one part."""
    edge, bend = np.zeros(part.shape, bool), np.zeros(part.shape, bool)
    edge[:, 1:] |= part[:, 1:] != part[:, :-1]
    edge[1:] |= part[1:] != part[:-1]
    z = np.where(np.isfinite(depth), depth, 9.)
    bend[:, 1:] |= np.abs(np.diff(z, axis=1)) > fold
    bend[1:] |= np.abs(np.diff(z, axis=0)) > fold
    return edge, bend & ~edge


def drawn(scene, start, way, shape, scale=2):
    image, part, depth = scene.cast(start, way, 238.)
    image, part, depth = image.reshape(*shape, 3), part.reshape(shape), depth.reshape(shape)
    edge, bend = lines(part, depth)
    image[bend] *= .72
    image[edge] *= .42
    return Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)).resize((shape[1] // scale, shape[0] // scale), Image.LANCZOS)


def from_afar(scene, side, width=1800, up=(0, 1, 0), box=None):
    """Parallel view from a direction. box: two corners in the car, to show only what lies between them."""
    d = np.array(side, float) / np.linalg.norm(side)
    right = np.cross(up, d) / np.linalg.norm(np.cross(up, d))
    top = np.cross(d, right)
    p = scene.p if box is None else np.array([[x, y, z] for x in (box[0][0], box[1][0]) for y in (box[0][1], box[1][1]) for z in (box[0][2], box[1][2])])
    a, b, c = p @ right, p @ top, scene.p @ d
    size = np.ptp(a) * 1.04 / width
    height = int(np.ptp(b) * 1.04 / size)
    x = (np.arange(width * 2) + .5) / 2 * size + a.min() - np.ptp(a) * .02
    y = b.max() + np.ptp(b) * .02 - (np.arange(height * 2) + .5) / 2 * size
    x, y = np.meshgrid(x, y)
    start = (x[..., None] * right + y[..., None] * top + (c.max() + 1) * d).reshape(-1, 3)
    return drawn(scene, start, np.broadcast_to(-d, start.shape), (height * 2, width * 2))


def from_near(scene, eye, target, field=70, width=1600, height=1100):
    """View from a place in the car, with perspective."""
    eye, target = np.array(eye, float), np.array(target, float)
    back = (eye - target) / np.linalg.norm(eye - target)
    right = np.cross((0, 1, 0), back) / np.linalg.norm(np.cross((0, 1, 0), back))
    up = np.cross(back, right)
    f = width / 2 / np.tan(np.radians(field / 2))
    x, y = np.meshgrid((np.arange(width * 2) + .5) / 2 - width / 2, height / 2 - (np.arange(height * 2) + .5) / 2)
    way = (x[..., None] / f * right + y[..., None] / f * up - back).reshape(-1, 3)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    return drawn(scene, np.broadcast_to(eye, way.shape), way, (height * 2, width * 2))


def over_photo(scene, time, box, width=1400, mix=.45):
    photo = Photo(time)
    x0, y0, x1, y1 = box
    k = (x1 - x0) / width
    height = round((y1 - y0) / k)
    u, v = np.meshgrid(x0 + (np.arange(width) + .5) * k, y0 + (np.arange(height) + .5) * k)
    eye, way = photo.ray(np.c_[u.ravel(), v.ravel()])
    image, part, depth = scene.cast(np.broadcast_to(eye, way.shape), way)
    image, part, depth = image.reshape(height, width, 3), part.reshape(height, width), depth.reshape(height, width)
    base = np.asarray(photo.picture(1.0))[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)]
    base = 255 * (cv2.resize(base, (width, height), interpolation=cv2.INTER_AREA) / 255.) ** .62
    out = np.where((part >= 0)[..., None], base * (1 - mix) + np.nan_to_num(image) * mix, base)
    edge, bend = lines(part, depth)
    out[bend], out[edge] = (0, 210, 255), (255, 230, 0)
    both = np.hstack([base, np.full((height, 8, 3), 255.), out])
    return Image.fromarray(np.clip(both, 0, 255).astype(np.uint8))


def save(image, name, title=""):
    if title:
        ImageDraw.Draw(image).text((14, 10), title, fill=(200, 30, 30), font=ImageFont.load_default(26))
    image.save(OUT / f"{name}.jpg", quality=88)
    print(OUT / f"{name}.jpg", image.size, flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    kind = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else "photos" if "--photos" in sys.argv else ""
    about = json.loads((HERE / "inside.json").read_text())["parts"]
    if kind in ("", "assembled"):
        whole = Scene()
        save(from_afar(whole, (-.9, .75, -.6)), "assembled-right-rear")
        save(from_afar(whole, (.9, .75, .7)), "assembled-left-front")
        save(from_afar(whole, (0, 1, .001), up=(0, 0, 1), width=1100), "assembled-top")
        cabin = Scene(skip=("door-seal-right", *SHUT_DOOR))
        save(from_near(cabin, (-1.05, 1.18, -.25), (.15, .62, .18), 80), "cabin-from-passenger-door")
        save(from_near(cabin, (.02, 1.12, -.62), (.03, .74, .55), 88), "cabin-from-rear")
        save(from_near(cabin, (0, 1.14, .10), (0, .66, -.95), 92), "cabin-rear-bench")
    if kind in ("", "details"):
        dash = Scene(only=lambda n: about[n]["catalogue"] and any(c["page"] in (31, 45, 47, 55, 59, 175, 177, 196, 197, 50, 208, 225, 226, 111, 191) for c in about[n]["catalogue"]) and "door" not in n and "seat" not in n)
        save(from_near(dash, (.02, 1.02, -.12), (.02, .72, .55), 84), "dashboard-front")
        save(from_near(dash, (.25, 1.02, 1.55), (.0, .74, .62), 62), "dashboard-behind")
        door = Scene(only=lambda n: about[n]["id"] in ("door-trim", "door-rail", "door-armrest", "door-inside-handle", "window-winder", "door-speaker", "window-channels", "door-latch", "door-locks", "door-hinges", "door-seals", "door-switches", "door-striker") and n.endswith("left"))
        save(from_afar(door, (-1, .15, .05)), "door-left-inside")
        save(from_afar(door, (1, .12, .12)), "door-left-behind-trim")
    if kind in ("", "car"):
        off = ("roof", "passenger-door", "glass", "window", "windscreen", "hood", "rear-fender-right", "boot-lid", "drip-rail", "wiper", "aerial")
        body = (HERE.parent / "body" / "taunus-coupe.glb", lambda n: not any(w in n for w in off))
        near = [(HERE.parent / g / f"{g}.glb", lambda n, w=words: any(k in n for k in w)) for g, words in (("front", ("steering-wheel", "steering-column")), ("systems", ("pedal", "heater-control")), ("drivetrain", ("gear-lever", "handbrake-lever")))]
        car = Scene(beside=[body, *near], skip=("door-seal-right", *SHUT_DOOR))
        save(from_afar(car, (-.75, .8, -.25), box=((-.9, .2, -2.2), (.9, 1.3, 1.1))), "car-without-roof")
        save(from_afar(car, (-1, .02, .0), box=((-.9, .2, -2.2), (.9, 1.3, 1.1))), "car-from-the-side")
    if kind in ("", "apart"):
        apart = Scene(shift=lambda n: np.array(about[n]["explode"]))
        save(from_afar(apart, (-.8, .65, -.8), width=2200), "apart-right-rear")
        save(from_afar(apart, (.8, .65, .8), width=2200), "apart-left-front")
        dash = Scene(shift=lambda n: np.array(about[n]["explode"]), only=lambda n: "seat" not in n and "door" not in n and "window" not in n and "rear" not in n and "boot" not in n and "plate" not in n)
        save(from_afar(dash, (-.55, .45, -.9), width=2200), "apart-dashboard")
    if kind in ("", "photos"):
        chosen = sys.argv[sys.argv.index("--photos") + 1].split(",") if "--photos" in sys.argv else PHOTOS
        closed = Scene(skip=("door-seal-right", *SHUT_DOOR))
        for time in chosen:
            save(over_photo(closed, time, PHOTOS.get(time) or (0, 0, Photo(time).width, Photo(time).height)), f"over-{time}", time)


if __name__ == "__main__":
    main()
