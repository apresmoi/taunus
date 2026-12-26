"""Pictures of this group: from any side, taken apart, and laid over the photos of the car.

Usage: tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/systems/views.py [name ...]
Writes to models/systems/pictures/. Without names it makes all of them.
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
MODELS = HERE.parent
sys.path.insert(0, str(MODELS))
from photos import Photo  # noqa: E402

OUT = HERE / "pictures"
FILES = {"systems": "systems/systems.glb", "engine": "engine/engine.glb", "accessories": "accessories/accessories.glb", "drivetrain": "drivetrain/drivetrain.glb", "front": "front/front.glb",
         "body": "body/taunus-coupe.glb", "structure": "structure/structure.glb"}
LIGHT = [(200, 205, 215), (225, 170, 110), (140, 190, 230), (170, 210, 150), (235, 205, 110), (215, 150, 150), (180, 165, 220), (150, 205, 200), (230, 190, 160), (190, 190, 150)]
LINES = [(0, 255, 255), (255, 255, 0), (255, 0, 255), (0, 255, 0), (255, 140, 0), (255, 80, 80), (130, 180, 255), (255, 255, 255)]


def parts(group="systems", pattern=".", apart=0.0, colour=None):
    """(name, vertices, faces, colour) of the parts whose name matches; apart 1 moves each by its full `explode`."""
    scene = trimesh.load(MODELS / FILES[group], process=False)
    known = json.loads((HERE / "systems.json").read_text())["parts"] if group == "systems" else {}
    out = []
    for name in sorted(scene.graph.nodes_geometry):
        if not re.search(pattern, name):
            continue
        place, key = scene.graph[name]
        m = scene.geometry[key]
        v = trimesh.transform_points(m.vertices, place) + apart * np.array(known.get(name, {}).get("explode", (0, 0, 0)))
        base = np.array(m.visual.material.baseColorFactor[:3] if m.visual.material.baseColorFactor is not None else (200, 200, 200), float)
        base = base * (255 if base.max() <= 1 else 1)
        c = LIGHT[len(out) % len(LIGHT)] if colour == "light" else colour if colour is not None else 45 + base * .82
        out.append((name, v, m.faces, np.array(c, float)))
    return out


class View:
    """A camera anywhere, with the same methods as photos.Photo."""

    def __init__(self, eye, target, degrees, width, height):
        self.width, self.height, self.focal = width, height, width / 2 / np.tan(np.radians(degrees / 2))
        self.position = np.array(eye, float)
        back = self.position - np.array(target, float)
        back /= np.linalg.norm(back)
        right = np.cross((0, 1, 0), back)
        right /= np.linalg.norm(right)
        self.rotation = np.stack([right, np.cross(back, right), back], 1)


def hits(things, camera, box, width):
    """What each pixel of a picture of `box` (pixels of the camera) shows: part, distance, normal, colour."""
    x0, y0, x1, y1 = box
    scale = width / (x1 - x0)
    height = round((y1 - y0) * scale)
    starts = np.cumsum([0] + [len(p[1]) for p in things[:-1]])
    m = trimesh.Trimesh(np.vstack([p[1] for p in things]), np.vstack([p[2] + s for p, s in zip(things, starts)]), process=False)
    whose = np.concatenate([np.full(len(p[2]), i) for i, p in enumerate(things)])
    x, y = np.meshgrid((np.arange(width) + .5) / scale + x0, (np.arange(height) + .5) / scale + y0)
    rays = np.stack([(x - camera.width / 2).ravel(), (camera.height / 2 - y).ravel(), np.full(x.size, -camera.focal)], 1)
    rays = rays / np.linalg.norm(rays, axis=1)[:, None] @ camera.rotation.T
    spots, which, face = RayMeshIntersector(m).intersects_location(np.broadcast_to(camera.position, rays.shape), rays, multiple_hits=False)
    part, away = np.full(x.size, -1), np.full(x.size, np.inf)
    normal, colour = np.zeros((x.size, 3)), np.zeros((x.size, 3))
    part[which], away[which] = whose[face], np.linalg.norm(spots - camera.position, axis=1)
    n = m.face_normals[face]
    normal[which] = np.where(((n * rays[which]).sum(1) > 0)[:, None], -n, n)
    colour[which] = np.array([p[3] for p in things])[whose[face]]
    return part.reshape(height, width), away.reshape(height, width), normal, colour, rays


def edges(part, away=None):
    e = np.zeros(part.shape, bool)
    e[:, 1:] |= part[:, 1:] != part[:, :-1]
    e[1:] |= part[1:] != part[:-1]
    if away is not None:
        a = np.where(np.isfinite(away), away, 1e3)
        e[:, 1:] |= np.abs(np.diff(a, axis=1)) > .02
        e[1:] |= np.abs(np.diff(a, axis=0)) > .02
    return e


def write_names(image, things, part, least, size=13, colours=None):
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(size)
    for i, thing in enumerate(things):
        where = np.argwhere(part == i)
        if len(where) > least:
            y, x = where[np.abs(where - np.median(where, 0)).sum(1).argmin()]
            wide = draw.textlength(thing[0], font=font)
            fill, rim = (colours[i % len(colours)], "black") if colours else ((150, 0, 0), "white")
            draw.text((min(max(2, x - wide / 2), image.width - wide - 2), y - size / 2), thing[0], fill=fill, font=font, stroke_width=2, stroke_fill=rim)
    return image


def framed(things, way, degrees, width, height, fill=.93):
    """A camera that looks at the parts from the side given by `way` and shows all of them, as large as they fit."""
    p = np.vstack([t[1] for t in things])
    way = np.array(way, float) / np.linalg.norm(way)
    target, far = (p.min(0) + p.max(0)) / 2, np.ptp(p, axis=0).max() * 4
    for _ in range(40):
        view = View(target + way * far, target, degrees, width, height)
        local = (p - view.position) @ view.rotation
        x, y = local[:, 0] / -local[:, 2] * view.focal, local[:, 1] / -local[:, 2] * view.focal
        target = target + (view.rotation[:, 0] * (x.min() + x.max()) + view.rotation[:, 1] * (y.min() + y.max())) / 2 * far / view.focal
        far *= max(np.ptp(x) / (width * fill), np.ptp(y) / (height * fill))
    return View(target + way * far, target, degrees, width, height)


def draw(things, way, degrees=28, width=1500, height=1050, names=False):
    camera = framed(things, way, degrees, width, height)
    part, away, normal, colour, rays = hits(things, camera, (0, 0, width, height), width)
    sun = np.array([.35, .8, .45]) / np.linalg.norm([.35, .8, .45])
    shade = .42 + .38 * np.clip(normal @ sun, 0, 1) + .25 * np.clip(-(normal * rays).sum(1), 0, 1)
    picture = np.where((part.ravel() >= 0)[:, None], np.clip(colour * shade[:, None] * 1.25, 0, 255), 246).reshape(height, width, 3)
    picture[edges(part, away)] *= .35
    image = Image.fromarray(picture.astype(np.uint8))
    return write_names(image, things, part, width * height / 9000) if names else image


def over_photo(time, pattern=".", box=None, width=1500, names=True, brighten=1.5, hidden_by=()):
    """Outlines of our parts over a photo. hidden_by: groups whose parts may hide them."""
    photo = Photo(time)
    box = box or (0, 0, photo.width, photo.height)
    things = parts("systems", pattern)
    part, away, *_ = hits(things, photo, box, width)
    if hidden_by:
        _, nearer, *_ = hits([p for g in hidden_by for p in parts(g)], photo, box, width)
        part = np.where(nearer < away - .004, -1, part)
    picture = photo.picture().convert("RGB")
    k = picture.width / photo.width
    picture = picture.crop([round(v * k) for v in box]).resize((part.shape[1], part.shape[0]), Image.LANCZOS)
    a = 255 * (np.asarray(picture).astype(float) / 255) ** (1 / brighten)
    e = edges(part)
    e[:, :-1] |= e[:, 1:]
    who = np.maximum(part, np.maximum(np.roll(part, 1, 0), np.roll(part, 1, 1)))
    a[e] = np.array(LINES, float)[who[e] % len(LINES)]
    image = write_names(Image.fromarray(a.astype(np.uint8)), things, part, 260, colours=LINES) if names else Image.fromarray(a.astype(np.uint8))
    ImageDraw.Draw(image).text((6, 6), time, fill="white", font=ImageFont.load_default(16), stroke_width=2, stroke_fill="black")
    return image


def sheet(images, columns=2):
    rows = [images[i:i + columns] for i in range(0, len(images), columns)]
    wide = max(i.width for i in images)
    out = Image.new("RGB", (wide * columns, sum(max(i.height for i in r) for r in rows)), "white")
    y = 0
    for r in rows:
        for k, i in enumerate(r):
            out.paste(i, (k * wide, y))
        y += max(i.height for i in r)
    return out


AXLES = "axle-housing|axle-cover|drum|propshaft|gearbox-(case|cover|extension)|bell-housing|lower-arm|shock"
HIDDEN_ABOVE = "^(?!.*(pedal|accel|distribution|control-cables|exhaust|pipe-rear|pipe-axle|supply|return-line|hose-rear|servo-push|pivot|link|jet|resistor))"
BAY = "^(?!exhaust|fuel-(tank|cap|filler|sender|supply|return)|brake-(pipe-(axle|rear$|front-(left|right))|hose)|.*pedal|accel|heater-(dist|control|blower-res)|wiper-(link|pivot)|washer-(jet|hose))"
REAR = "^(exhaust|fuel-(tank|cap|filler|sender|supply|return)|brake-(pipe-axle|hose|pipe-rear$))"
CABIN = "pedal|accel|brake-(light|servo)|heater-(dist|control|blower-res)|wiper|washer-(jet|hose)"


def beside(page, box, pattern, way, apart=0.0, turn=0):
    """A drawing of Ford's catalogue and the model from about the same side. box: shares of the page's width and height."""
    image = Image.open(MODELS.parents[2] / f"docs/catalogue/pages/p{page:03}.jpg").convert("RGB")
    piece = image.crop([round(v * s) for v, s in zip(box, (image.width, image.height) * 2)]).rotate(turn, expand=True)
    scale = min(950 / piece.width, 760 / piece.height)
    piece = piece.resize((round(piece.width * scale), round(piece.height * scale)), Image.LANCZOS)
    left = Image.new("RGB", (950, 760), "white")
    left.paste(piece, ((950 - piece.width) // 2, (760 - piece.height) // 2))
    return [left, draw(parts("systems", pattern, apart, "light"), way, 24, 950, 760)]


PICTURES = {
    "assembled-front": lambda: draw(parts(), (.62, .48, 1), 30, 1900, 1150),
    "assembled-rear": lambda: draw(parts(), (-.62, .52, -1), 30, 1900, 1150),
    "assembled-below": lambda: draw(parts(), (.75, -.75, -.7), 30, 1900, 1150),
    "exploded-bay": lambda: draw(parts("systems", BAY, .9), (.55, .55, 1), 26, 2000, 1500, True),
    "exploded-rear": lambda: draw(parts("systems", REAR, .9), (-.55, .55, -1), 30, 2000, 1400, True),
    "exploded-cabin": lambda: draw(parts("systems", CABIN, .9), (.75, .45, -.8), 26, 2000, 1400, True),
    "exploded-all": lambda: draw(parts(apart=1), (.62, .5, 1), 30, 2000, 1300),
    "with-engine-and-axles": lambda: draw(parts(colour=(235, 150, 70)) + parts("engine", "block|head$|cover|pan", colour=(200, 204, 212)) + parts("drivetrain", AXLES, colour=(176, 186, 200)) + parts("body", "tyre", colour=(120, 124, 130)),
                                          (.72, .55, 1), 30, 1900, 1200),
    "with-floor-and-rails": lambda: draw(parts(colour=(235, 150, 70)) + parts("structure", colour=(200, 206, 214)), (.55, -1, -.45), 30, 1900, 1300),
    "catalogue": lambda: sheet(beside(172, (.10, .05, .98, .84), "exhaust", (1, .75, .25), 0, -90) + beside(169, (.2, .05, 1, .53), "fuel-(tank|cap|filler|sender)", (.45, .42, 1), .35)
                               + beside(143, (.10, .06, .95, .50), "pedal|brake-light", (.9, .35, -.45), .55) + beside(47, (.02, .05, 1, .47), "heater-(case|core|blower-(plate|motor|wheel))", (.45, .5, -1), .7)
                               + beside(50, (.03, .10, 1, .80), "wiper", (.35, .7, -1), .55) + beside(167, (.10, .05, .95, .56), "radiator|fan", (.5, .35, -1), .55)),
    "photos-exhaust": lambda: sheet([over_photo("162552", "exhaust", (0, 0, 2200, 900), 1000), over_photo("162614", "exhaust", (900, 0, 2900, 1000), 1000), over_photo("162546", "exhaust", (0, 0, 2600, 1000), 1000),
                                     over_photo("162544", "exhaust", (0, 0, 2300, 900), 1000), over_photo("162516", "exhaust", (900, 0, 2200, 800), 1000), over_photo("162556", "exhaust", (0, 300, 1500, 950), 1000),
                                     over_photo("162518", "exhaust", (500, 700, 1300, 1160), 1000, brighten=2), over_photo("162520", "exhaust", (0, 700, 800, 1160), 1000, brighten=2)]),
    "photos-tank-and-axle": lambda: sheet([over_photo("162544", "fuel|axle|hose-rear", (0, 0, 3131, 1100), 1000), over_photo("162542", "fuel|axle", (0, 0, 2800, 984), 1000), over_photo("162526", "fuel", (300, 400, 2300, 1100), 1000, brighten=2.2),
                                           over_photo("162516", "fuel", (1700, 200, 3131, 800), 1000, brighten=2.2), over_photo("162556", "fuel", (700, 200, 2200, 900), 1000, brighten=1.9),
                                           over_photo("162542", "fuel", (1100, 640, 1800, 960), 1000, brighten=1.9)]),
    "photos-brakes": lambda: sheet([over_photo("161642", "brake", (600, 350, 1900, 1464), 1000, brighten=1.8), over_photo("161647", "brake", (800, 200, 2100, 1400), 1000, brighten=1.8),
                                    over_photo("161713", "brake-(pipe|control)", (100, 2000, 1150, 3131), 1000, brighten=1.8), over_photo("161640", "brake-(pipe|control)", (500, 750, 1300, 1464), 1000, brighten=2.2)]),
    "photos-servo": lambda: sheet([over_photo("161606", "brake-servo", (1050, 600, 1950, 1200), 1000, brighten=2.4), over_photo("161640", "brake-servo", (1650, 500, 2550, 1100), 1000, brighten=2.4),
                                   over_photo("161808", "brake-servo", (1450, 200, 2350, 800), 1000, brighten=2.4), over_photo("161642", "brake-servo", (2150, 300, 3050, 900), 1000, brighten=2.4)]),
    "photos-heater": lambda: sheet([over_photo("161551", "heater|choke-hose-feed", (0, 0, 2200, 1464), 1000), over_photo("161553", "heater|choke-hose-feed", (0, 0, 2200, 1464), 1000),
                                    over_photo("161555", "heater|radiator-hose-upper|thermostat", (0, 100, 2800, 1464), 1000), over_photo("161540", "heater-(?!control|dist)|washer", None, 1000)]),
    "photos-bay": lambda: over_photo("151019", HIDDEN_ABOVE, None, 2000),
    "photos-cooling": lambda: sheet([over_photo("161435", "radiator|fan|overflow|thermostat", (0, 2500, 1464, 3131), 1000), over_photo("161934", "radiator-hose", None, 1000), over_photo("161903", "radiator-hose", (900, 0, 3131, 1043), 1000),
                                     over_photo("161957", "fuel-(filter|hose|return)|overflow", (200, 1300, 1464, 2300), 1000), over_photo("162014", "radiator|fan", (0, 1500, 1464, 3000), 1000, brighten=2),
                                     over_photo("161655", "radiator|fan", None, 1000, brighten=2)]),
    "photos-cabin": lambda: sheet([over_photo("162330", "pedal|accelerator-(pedal|lever)", (400, 1100, 1464, 2000), 1000, brighten=2.2), over_photo("162302", "heater-control$", (500, 950, 1200, 1400), 1000)]),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or PICTURES:
        image = PICTURES[name]()
        image.save(OUT / f"{name}.jpg", quality=88)
        print(f"{name}.jpg {image.size}")
