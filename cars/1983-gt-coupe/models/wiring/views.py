"""Pictures of the looms: laid over the owner's photos, and seen inside the car.

Usage, from the project folder:
  ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/wiring/views.py photos [time ...]     into renders/over-<time>.jpg
  tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/wiring/views.py car        into renders/car-*.png

Over the photos, what something else hides is drawn as a thin outline: the scan decides that in the engine bay, the
models of the other parts elsewhere. In the car, the other parts are pale
and the looms shine through them. Needs numpy, scipy, trimesh with embree, opencv and Pillow.
"""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import PUBLISHED

import cv2
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import frame  # noqa: E402
from photos import Photo, crop  # noqa: E402

RENDERS = HERE / "renders"
OTHERS = ["body/taunus-coupe.glb", "engine/engine.glb", "accessories/accessories.glb", "systems/systems.glb", "front/front.glb", "drivetrain/drivetrain.glb", "inside/inside.glb", "structure/structure.glb"]
OVER = {  # photo: the part of it that shows looms, and how much to brighten it
    "161704": ((500, 950, 1464, 2700), 1.6), "161812": ((300, 540, 2050, 1330), 1.7), "161615": ((800, 0, 2400, 1200), 1.8), "161617": ((650, 250, 2250, 1464), 1.8), "151047": ((2150, 0, 2700, 620), 2.4), "151050": ((2150, 480, 2700, 1120), 2.4), "151107": ((400, 1060, 860, 1464), 2.6), "151057": ((1380, 160, 1980, 620), 1.9), "151031": ((1850, 650, 3131, 1300), 1.7), "161630": ((0, 0, 1250, 960), 2.4), "161903": ((1120, 430, 1520, 690), 2.2), "162556": ((520, 480, 1220, 940), 2.8), "151110": ((240, 780, 740, 1220), 2.6), "161708": ((200, 600, 1464, 2500), 1.6), "161719": ((100, 300, 1200, 1500), 1.6), "161603": ((400, 0, 2300, 1000), 1.6), "161601": ((300, 0, 1900, 1200), 1.6),
    "161545": ((300, 200, 2200, 1464), 1.8), "161547": ((0, 500, 1900, 1464), 1.8), "151059": ((100, 500, 3000, 1464), 1.8), "151123": ((400, 0, 1464, 2850), 1.6), "161758": ((0, 0, 2400, 1464), 1.6),
    "162022": ((0, 900, 1464, 2100), 1.6), "161940": ((0, 200, 1200, 1300), 1.7), "162330": None, "162322": None, "162430": None, "162520": ((700, 100, 1950, 700), 1.8), "162320": None,
}


def parts(path):
    """Every node of a model with its colour, in the car's frame, metres."""
    scene = trimesh.load(path, process=False)
    for name in scene.graph.nodes_geometry:
        place, key = scene.graph[name]
        mesh = scene.geometry[key]
        base = getattr(getattr(mesh.visual, "material", None), "baseColorFactor", None)
        yield name, trimesh.Trimesh(trimesh.transform_points(mesh.vertices, place), mesh.faces, process=False), np.asarray(base[:3] if base is not None else (150, 150, 150), float)


def display(linear):
    c = np.asarray(linear) / 255
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255


def over_photo(time, looms, scan, models):
    """The looms on a photo: filled where they can be seen, as an outline where something stands before them."""
    photo, (box, bright) = Photo(time), OVER.get(time) or (None, 1.7)
    left, top, right, bottom = box or (0, 0, photo.width, photo.height)
    width = 1500 if right - left > (bottom - top) * .8 else 1000
    zoom = width / (right - left)
    plain = np.asarray(crop(photo, box, width, bright)).copy()
    paint, seen, outline = plain.copy(), np.zeros(plain.shape[:2], np.uint8), plain.copy()
    shapes_, names = [], []
    for node, mesh, colour in looms:
        colour = display(colour)
        spots, depth = photo.project(mesh.vertices)
        spots = (spots - [left, top]) * zoom
        faces = mesh.faces[(depth[mesh.faces] > .05).all(1)]
        one, two, three = (mesh.vertices[faces[:, k]] for k in range(3))
        normal = np.cross(two - one, three - one)
        towards = np.einsum("ij,ij->i", normal, photo.position - one) > 0
        faces, normal = faces[towards], normal[towards]
        if not len(faces):
            continue
        middle = mesh.vertices[faces].mean(1)
        inside = ((spots[faces].mean(1) > 0) & (spots[faces].mean(1) < [plain.shape[1], plain.shape[0]])).all(1)
        free = np.ones(len(faces), bool)
        cover = scan if photo.area == "Engine" else models
        if cover is not None:
            way = middle - photo.position
            far = np.linalg.norm(way, axis=1)
            hits, which, _ = cover.intersects_location(np.tile(photo.position, (len(way), 1)), way / far[:, None], multiple_hits=False)
            first = np.full(len(way), np.inf)
            first[which] = np.linalg.norm(hits - photo.position, axis=1)
            free = first > far - .022
        shade = .55 + .45 * np.abs(normal @ photo.rotation[:, 2]) / np.maximum(np.linalg.norm(normal, axis=1), 1e-12)
        shapes_ += [(d, s, f, colour * k) for d, s, f, k, i in zip(depth[faces].mean(1), spots[faces], free, shade, inside) if i]
        if (inside & free).sum() > 8:
            names.append((node.rsplit("_", 1)[0] if node[-1].isdigit() else node, np.median(spots[faces][inside & free].mean(1), axis=0)))
    for _, spots, free, colour in sorted(shapes_, key=lambda s: -s[0]):
        corners = (spots * 8).round().astype(np.int32)
        if free:
            cv2.fillConvexPoly(paint, corners, colour.tolist(), cv2.LINE_AA, 3)
            cv2.fillConvexPoly(seen, corners, 255, 8, 3)
        else:
            cv2.polylines(outline, [corners], True, (255, 120, 40), 1, cv2.LINE_AA, 3)
    mixed = np.where(seen[..., None] > 0, (.35 * plain + .65 * paint).astype(np.uint8), (.75 * plain + .25 * outline).astype(np.uint8))
    edges, _ = cv2.findContours(seen, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(mixed, edges, -1, (255, 235, 60), 1, cv2.LINE_AA)
    image = Image.fromarray(mixed)
    draw, font, written = ImageDraw.Draw(image), ImageFont.load_default(15), set()
    for name, (x, y) in names:
        if name not in written:
            written.add(name)
            draw.text((np.clip(x + 6, 0, image.width - 160), y), name, fill="white", font=font, stroke_width=2, stroke_fill="black")
    image.save(RENDERS / f"over-{time}.jpg", quality=88)
    print(f"over-{time}.jpg {image.size}")


def look(name, side, target, wide, size, looms, others, up=(0, 1, 0), through=.35):
    """The looms in the car without perspective, seen from the direction `side`; `wide` metres across."""
    back = np.asarray(side, float) / np.linalg.norm(side)
    right = np.cross(up, back)
    right /= np.linalg.norm(right)
    over = np.cross(back, right)
    w, h = size
    x, y = np.meshgrid((np.arange(w) + .5 - w / 2) * wide / w, (h / 2 - np.arange(h) - .5) * wide / w)
    starts = np.asarray(target) + back * 6 + x.reshape(-1, 1) * right + y.reshape(-1, 1) * over
    ways = np.tile(-back, (w * h, 1))
    light = np.array([.35, .85, .4]) @ np.stack([right, over, back])
    light /= np.linalg.norm(light)

    def shot(pieces):
        everything = trimesh.util.concatenate([m for _, m, _ in pieces])
        colours = np.vstack([np.tile(display(c), (len(m.faces), 1)) for _, m, c in pieces])
        face = RayMeshIntersector(everything).intersects_first(starts, ways)
        hit = face >= 0
        normal = everything.face_normals[np.maximum(face, 0)]
        facing = np.abs(normal @ back)
        picture = colours[np.maximum(face, 0)] * (.45 + .4 * np.clip(normal @ light, 0, 1) + .25 * facing)[:, None]
        near = np.where(hit, everything.vertices[everything.faces[np.maximum(face, 0), 0]] @ back, -np.inf)
        return hit, picture, near

    hit, looms_picture, near = shot(looms)
    canvas = np.full((w * h, 3), 250.0)
    if others:
        hit_other, other_picture, near_other = shot(others)
        grey = 150 + .35 * other_picture.mean(1, keepdims=True)
        canvas[hit_other] = np.repeat(np.clip(grey, 0, 245), 3, 1)[hit_other]
        front = hit & (near >= near_other - .02)
        behind = hit & ~front
        canvas[behind] = (1 - through) * canvas[behind] * .75 + through * looms_picture[behind] * .8
        canvas[front] = looms_picture[front]
    else:
        canvas[hit] = looms_picture[hit]
    Image.fromarray(np.clip(canvas, 0, 255).reshape(h, w, 3).astype(np.uint8)).resize((w // 2, h // 2), Image.LANCZOS).save(RENDERS / f"{name}.png")
    print(f"{name}.png")


def scan_of_engine_bay():
    mesh = trimesh.load(PUBLISHED / "private/scan/engine-bay.glb", force="mesh", process=False)
    return RayMeshIntersector(trimesh.Trimesh(frame.scan_to_car(mesh.vertices), mesh.faces, process=False))


if __name__ == "__main__":
    RENDERS.mkdir(exist_ok=True)
    what, chosen = (sys.argv[1] if len(sys.argv) > 1 else "photos"), sys.argv[2:]
    looms = list(parts(HERE / "wiring.glb"))
    if what == "photos":
        scan = scan_of_engine_bay()
        solid = [m for f in ("body/taunus-coupe.glb", "inside/inside.glb", "accessories/accessories.glb", "systems/systems.glb") if (HERE.parent / f).exists() for n, m, _ in parts(HERE.parent / f) if not any(k in n for k in ("glass", "window", "windscreen", "driver-door", "passenger-door", "lens"))]
        models = RayMeshIntersector(trimesh.util.concatenate(solid))
        for time in chosen or OVER:
            over_photo(time, looms, scan, models)
    else:
        others = [p for f in OTHERS if (HERE.parent / f).exists() for p in parts(HERE.parent / f)]
        bay = [p for p in others if not any(k in p[0] for k in ("hood", "windscreen", "roof", "cowl", "air-filter", "wiper-left", "wiper-right"))]
        shell = [p for p in others if any(k in p[0] for k in ("fender", "door", "sill", "roof", "panel", "boot", "wheel", "tyre", "bumper", "lamp", "frame", "windscreen", "window", "cowl", "grille"))]
        dash = [p for p in others if p[0].startswith(("dash-panel", "dash-dimmer", "instrument-circuit", "column", "steering-wheel", "steering-column", "hazard", "heated-window", "cigar", "radio", "pedal", "brake-pedal", "clutch-pedal", "brake-light", "light-wiper", "indicator-stalk",
                                                         "ignition", "heater-control", "flasher", "wiper-relay", "ac-control", "voltmeter", "oil-pressure-gauge", "fuse-box"))]
        rear = [p for p in others if any(k in p[0] for k in ("tail-lamp", "rear-bumper", "rear-plate", "fuel-tank", "fuel-sender", "rear-wheel-house", "floor-boot", "number-plate"))]
        look("car-looms-side", (1, .25, .15), (0, .72, -.1), 4.7, (3600, 1500), looms, [])
        look("car-looms-top", (0, 1, .0001), (0, .6, -.1), 4.7, (3600, 1500), looms, shell, up=(1, 0, 0), through=.9)
        look("car-engine-bay", (0, 1, .35), (0, .65, 1.35), 1.7, (3000, 2400), looms, bay, through=.5)
        look("car-front-driver", (-.8, 1, .7), (.35, .7, 1.3), 1.1, (2800, 2000), looms, bay, through=.5)
        look("car-front-passenger", (.8, 1, .5), (-.35, .65, 1.3), 1.1, (2800, 2000), looms, bay, through=.5)
        look("car-dashboard", (.1, .5, 1), (0, .75, .65), 1.7, (3000, 1700), looms, dash, through=.7)
        look("car-rear", (.45, .6, -.9), (0, .8, -1.7), 2.0, (3000, 2000), looms, rear, through=.7)
