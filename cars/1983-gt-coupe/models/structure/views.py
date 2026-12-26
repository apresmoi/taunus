"""Draws the group and lays it over the photos. A small ray caster, so that it needs neither Blender nor much memory.

Usage: ~/.venvs/taunus-structure/bin/python views.py [below above side front apart together drawings ...] [--photos 162549,161910]
Pictures go into renders/. Without arguments it draws everything. Over the photos the parts of the other groups hide what lies behind them.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
OUT = HERE / "renders"
GROUPS = {"body": "taunus-coupe.glb", "front": "front.glb", "drivetrain": "drivetrain.glb", "systems": "systems.glb", "engine": "engine.glb", "accessories": "accessories.glb", "inside": "inside.glb", "wiring": "wiring.glb"}
PHOTOS = ("162544", "162546", "162549", "162552", "162559", "162602", "162611", "162614", "162516", "161910", "162342", "162255", "162126", "162136", "161540", "161640", "161839", "161841", "162518", "162523")
OUTSIDE = ("161839", "161841", "162518", "162523")                     # here the bodywork stands before the structure
STAND_INS = ("boot-well", "front-panel_2")                            # of the bodywork, for parts of this group


# Ford's drawings to compare with: page, box in its pixels, the parts it shows, the direction it is seen from
DRAWINGS = {
    "rails-front": (19, (180, 250, 1430, 1080), "inner-wing|front-rail", (.62, .42, .70)), "rails-rear": (19, (200, 1080, 1450, 1870), "centre-rail|rear-rail", (.62, .55, .70)),
    "floor": (21, (270, 900, 1420, 1480), "floor-(front|rear)|tunnel|crossmember-(front|rear)$|seat-rail-plates|lever|sill", (.55, .72, .80)), "boot": (21, (560, 360, 1260, 760), "floor-boot|well|rear-beam|wheel-bracket", (.42, .62, .85)),
    "front": (36, (380, 240, 1110, 760), "inner-wing|front-rail|radiator|hood-hinge|battery|bulkhead", (.62, .55, .80)), "bulkhead": (39, (300, 960, 860, 1360), "bulkhead|water-channel", (.30, .50, .85)),
    "shelf": (91, (560, 1030, 1330, 1840), "parcel|backrest", (.55, .55, .85)), "side-panel": (82, (520, 520, 1000, 980), "quarter-inner-(panel|braces)-right", (.75, .25, .55)), "boot-inside": (163, (130, 930, 840, 1570), "floor-boot|well|rear-beam|spare|jack$|wrench|parcel-shelf-end", (.50, .62, -.80)),
}


class Scene:
    """Triangles in metres with a colour and an owner."""

    def __init__(self):
        self.p, self.f, self.c, self.o, self.names, self.count = [], [], [], [], [], 0

    def mesh(self, name, points, faces, colour):
        self.p.append(np.asarray(points, float))
        self.f.append(np.asarray(faces, np.int64) + self.count)
        self.c.append(np.tile(np.asarray(colour, float), (len(faces), 1)))
        self.o.append(np.full(len(faces), len(self.names)))
        self.names.append(name)
        self.count += len(points)
        return self

    def file(self, path, shift=None, keep=None, colour=None):
        scene = trimesh.load(path, process=False)
        for node in scene.graph.nodes_geometry:
            if keep and not keep(node):
                continue
            place, geometry = scene.graph[node]
            mesh = scene.geometry[geometry]
            own = getattr(getattr(mesh.visual, "material", None), "baseColorFactor", None)
            tint = np.array(own[:3] if own is not None else (150, 150, 150), float)
            tint = tint / 255 if tint.max() > 1 else tint
            tint = np.clip(tint ** (1 / 2.2) * 235 + 20, 0, 255)
            self.mesh(node, trimesh.transform_points(mesh.vertices, place) + (shift(node) if shift else 0), mesh.faces, colour if colour is not None else tint)
        return self

    def ready(self):
        self.points, self.faces, self.colours, self.owner = (np.concatenate(a) for a in (self.p, self.f, self.c, self.o))
        t = self.points[self.faces]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        self.rays = RayMeshIntersector(trimesh.Trimesh(self.points, self.faces, process=False))
        return self

    def cast(self, start, way, light):
        hit = self.rays.intersects_first(start, way)
        k = hit >= 0
        image, owner = np.full((len(start), 3), 250.0), np.full(len(start), -1)
        n = self.n[hit[k]]
        n = np.where((n * way[k]).sum(1, keepdims=True) > 0, -n, n)
        light = np.asarray(light, float) / np.linalg.norm(light)
        shade = .34 + .50 * np.clip(n @ light, 0, 1) + .28 * np.clip(-(n * way[k]).sum(1), 0, 1)
        image[k], owner[k] = np.clip(self.colours[hit[k]] * shade[:, None], 0, 255), self.owner[hit[k]]
        return image, owner, n, k


def edges(owner, bend=None):
    e = np.zeros(owner.shape, bool)
    e[:, 1:] |= owner[:, 1:] != owner[:, :-1]
    e[1:] |= owner[1:] != owner[:-1]
    if bend is not None:
        there = owner >= 0
        e[:, 1:] |= there[:, 1:] & there[:, :-1] & ((bend[:, 1:] * bend[:, :-1]).sum(2) < .93)
        e[1:] |= there[1:] & there[:-1] & ((bend[1:] * bend[:-1]).sum(2) < .93)
    return e


def trace(scene, height, width, rays, light=(.35, .85, .4)):
    """Casts a picture in strips, which keeps the memory low. rays(rows) gives the starts and directions for these rows of pixels."""
    image, owner, normal = np.empty((height, width, 3), np.float32), np.empty((height, width), np.int32), np.zeros((height, width, 3), np.float32)
    for top in range(0, height, 160):
        rows = np.arange(top, min(top + 160, height))
        colour, who, n, hit = scene.cast(*rays(rows), light)
        image[rows], owner[rows] = colour.reshape(-1, width, 3), who.reshape(-1, width)
        facing = np.zeros((len(hit), 3), np.float32)
        facing[hit] = n
        normal[rows] = facing.reshape(-1, width, 3)
    return image, owner, normal


def parallel(scene, side, up=(0, 1, 0), width=1800, box=None, light=None, smooth=2):
    """View without perspective from the direction `side`."""
    d = np.array(side, float) / np.linalg.norm(side)
    right = np.cross(up, d) / np.linalg.norm(np.cross(up, d))
    top = np.cross(d, right)
    a, b, c = scene.points @ right, scene.points @ top, scene.points @ d
    a0, a1, b0, b1 = (a.min(), a.max(), b.min(), b.max()) if box is None else box
    size = (a1 - a0) * 1.03 / width
    height = int((b1 - b0) * 1.03 / size)
    s = smooth
    across = (np.arange(width * s) + .5) / s * size + a0 - (a1 - a0) * .015

    def rays(rows):
        x, y = np.meshgrid(across, b1 + (b1 - b0) * .015 - (rows + .5) / s * size)
        start = (x[..., None] * right + y[..., None] * top + (c.max() + 1) * d).reshape(-1, 3)
        return start, np.broadcast_to(-d, start.shape)
    image, owner, normal = trace(scene, height * s, width * s, rays, light or (d * .7 + top * .6 + right * .35))
    image[edges(owner, normal)] *= .5
    return Image.fromarray(image.astype(np.uint8)).resize((width, height), Image.LANCZOS)


def over_photo(scene, time, width=1500, strength=.45, box=None, brighten=1.8, own=None):
    """The photo beside the photo with the model over it. Of the parts from number `own` on nothing is drawn: they only hide what lies behind them."""
    sys.path.insert(0, str(HERE.parent))
    mine = sys.modules.pop("measurements", None)
    from photos import Photo, crop
    if mine:
        sys.modules["measurements"] = mine
    photo = Photo(time)
    x0, y0, x1, y1 = box or (0, 0, photo.width, photo.height)
    width = width if x1 - x0 > y1 - y0 else round(width * .6)
    base = np.asarray(crop(photo, (x0, y0, x1, y1), width, brighten)).astype(np.float32)
    h, w = base.shape[:2]

    def rays(rows):
        x, y = np.meshgrid(x0 + (np.arange(w) + .5) * (x1 - x0) / w, y0 + (rows + .5) * (y1 - y0) / h)
        at, way = photo.ray(np.stack([x.ravel(), y.ravel()], 1))
        return np.broadcast_to(at, way.shape), way
    image, owner, normal = trace(scene, h, w, rays)
    if own is not None:
        other = owner >= own
        owner[other], normal[other] = -1, 0
    out = np.where((owner >= 0)[..., None], base * (1 - strength) + image * strength, base)
    lines = edges(owner, normal)
    out[lines] = out[lines] * .25 + np.array([60, 255, 150]) * .75
    return Image.fromarray(np.concatenate([base, out], 0 if w > h else 1).clip(0, 255).astype(np.uint8))


def beside_drawing(key, width=1400):
    """Ford's drawing over a render of the same parts from about the same side."""
    page, box, parts, side = DRAWINGS[key]
    drawing = Image.open(HERE.parents[3] / f"docs/catalogue/pages/p{page:03d}.jpg").convert("RGB").crop(box)
    drawing = drawing.resize((width, round(width * drawing.height / drawing.width)), Image.LANCZOS)
    scene = Scene().file(HERE / "structure.glb", keep=lambda node: re.search(parts, node))
    scene.c = [np.clip(c + 70, 0, 255) for c in scene.c]
    render = parallel(scene.ready(), side, width=width)
    both = Image.new("RGB", (width, drawing.height + render.height + 10), "white")
    both.paste(drawing, (0, 0))
    both.paste(render, (0, drawing.height + 10))
    return both


def save(image, name, title=""):
    OUT.mkdir(exist_ok=True)
    if title:
        ImageDraw.Draw(image).text((14, 8), title, fill=(200, 30, 30), font=ImageFont.load_default(24))
    image.save(OUT / f"{name}.jpg", quality=88)
    print(OUT / f"{name}.jpg", image.size, flush=True)


def others(scene, groups=tuple(g for g in GROUPS if g != "body"), keep=None):
    for group in groups:
        path = HERE.parent / group / GROUPS[group]
        if path.exists():
            scene.file(path, keep=keep)
    return scene


def main():
    wanted = [a for a in sys.argv[1:] if not a.startswith("--") and not a[:1].isdigit()]
    chosen = sys.argv[sys.argv.index("--photos") + 1].split(",") if "--photos" in sys.argv else PHOTOS if not wanted else ()
    model = HERE / "structure.glb"
    about = json.loads((HERE / "structure.json").read_text())["parts"]
    all_ = not wanted and "--photos" not in sys.argv
    group = Scene().file(model).ready()
    for name, side, up, width in (("below", (.25, -1, -.35), (0, 0, 1), 1000), ("above", (-.35, 1, -.55), (0, 1, 0), 1800), ("side", (1, .18, .12), (0, 1, 0), 1800), ("front", (.5, .45, 1), (0, 1, 0), 1800)):
        if all_ or name in wanted:
            save(parallel(group, side, up, width), name)
    if all_ or "apart" in wanted:
        apart = Scene().file(model, lambda node: np.array(about[node]["explode"])).ready()
        for name, side in (("apart", (-.45, .6, .75)), ("apart-below", (.45, -.75, -.6))):
            save(parallel(apart, side, width=2000), name)
    if all_ or "together" in wanted:
        both = others(Scene().file(model)).ready()
        save(parallel(both, (.25, -1, -.35), (0, 0, 1), 1000), "together-below")
        save(parallel(both, (-.45, .75, .8)), "together-above")
        del both
    if all_ or "drawings" in wanted:
        for key, (page, *_) in DRAWINGS.items():
            save(beside_drawing(key), f"drawing-{key}", f"p. {page}")
    for groups, times in ((tuple(GROUPS), [t for t in chosen if t in OUTSIDE]), (tuple(g for g in GROUPS if g != "body"), [t for t in chosen if t not in OUTSIDE])):
        if times:
            hidden = Scene().file(model)
            own = len(hidden.names)
            others(hidden, groups, lambda node: node not in STAND_INS).ready()
            for time in times:
                save(over_photo(hidden, time, own=own), f"over-{time}", time)


if __name__ == "__main__":
    main()
