"""Paints the owner's photos onto the 3D parts of the car.

  tools/heavy python tools/paint/paint.py                 every group whose models or photos have changed since
  tools/heavy python tools/paint/paint.py engine body     these groups, in any case

Writes into models/painted/, for each group:

  <group>.glb    a copy of its models in which what photos show has places in an image (TEXCOORD_0, from its top left)
  <group>.webp   that image. Its alpha says how sure the colour is: 0 is where no photo shows the surface
  <group>.json   which models were painted ("source", a sha256), how fine the image is ("texel", in millimetres per pixel),
                 and for each part how much of its surface is painted, its typical colour, and from which photos it comes.
                 A part of several materials has "colors" by material instead of "color"

What mirrors its surroundings, such as the black bodywork, stays plain, except where it is rusty. So do the number plates.
First it finds the cameras (cameras.py), if that has not been done yet, and how the parts lie in the photos (fit.py), if
their models or the cameras have changed.
"""
import argparse
import hashlib
import json
import pickle
import re
import subprocess
import sys
import time as clock
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

import cameras
import car
import choose
import fit
import light
import spots
import unfold
from glb import Glb
from seen import Shown, see

OUT = car.root / "models/painted"
SIZE = 4096  # pixels, the side of the image
FINE = {"accessories": 0.45, "engine": 0.45, "wiring": 0.45, "body": 0.6, "systems": 0.6, "inside": 0.8}  # millimetres per pixel, where possible
FINE_ELSE = 0.9
COARSER = {"inner": 2.2, "tyre": 1.3}  # materials that need not be as fine, because one hardly sees them or they are plain
COARSEST = 4  # millimetres per pixel of a photo; what is seen worse is not seen
APART = 5.5  # pixels of the image between the spots that get a photo
LOOK = 0.003  # metres between the spots with which surfaces are looked for
LEAST = 1e-4  # square metres of a shape that have to be seen for it to be painted
FADE, BESIDE = 0.015, 0.021  # metres beside what is seen over which the paint fades out, and that get a place in the image too
HUGE = 1e-3  # square metres; larger triangles only get a place if enough of them is seen
SIDES = 0.006  # metres that opposite directions count for when the nearest spot is looked for
PICTURES = 12  # photos that are kept in memory
BYTES = 4e6  # of the image, at most
COLOURED = re.compile("blue|green|violet|purple|tube|plate|print")  # materials that may well be bluish or greenish
RUST, GRAIN = 0.11, 0.004  # how light rust is, and metres between the spots with which it is looked for
LAMPS = {"clear", "yellow", "orange", "red"}  # materials whose colour spills over onto the paint beside them, and up to where
SPILL = 0.04

started = clock.time()


def say(text):
    print(f"{clock.time() - started:5.0f} s  {text}", flush=True)


def paintable(surface):
    """Whether photos can show what a surface looks like."""
    return surface.material not in car.MIRRORS and surface.part not in ("body/front-plate", "body/rear-plate")


class Shape:
    """A set of triangles that equal parts share, on the one of these parts that the photos show best, open or shut. `points`
    are where the photos show it, `true` where the model has it."""

    def __init__(self, models, number):
        surface = models.surfaces[number]
        self.number, self.key, self.node, self.material = number, surface.shape, surface.node, surface.material
        self.true, self.points, self.normals, self.faces = surface.points, models.points(number), surface.normals, surface.faces


def unit(ways):
    return ways / np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)


def area_of(corners):
    return np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2


class Studio:
    """The car as the photos show it: its models, the photos' cameras, and what stood how in which photo."""

    def __init__(self, shots):
        self.shots = shots
        self.models = fit.shifted({group: fit.load(group) for group in car.GROUPS})
        self.stood = [self.models.stood(shot) for shot in shots]
        names = {}  # what is print or a seam has no outline of its own
        self.owner = np.array([names.setdefault(fit.home(surface.part), len(names)) for surface in self.models.surfaces] + [-1])

    def see(self, points, normals, surface):
        """For each photo, which of these places on surfaces it shows well, and how coarsely."""

        def one(view, i):
            usable = np.flatnonzero(self.stood[i][surface])
            seen, size = see(view, self.shots[i], points[usable], normals[usable], steep=0.2)
            return usable[seen].astype(np.int32), size

        return self.models.each_view(self.stood, one)

    def shown(self, points, normals, surface, picture):
        return Shown(self.models, self.stood, self.shots, points, normals, surface, self.owner, picture)


def look(studio, group):
    """The shapes of a group that photos show, which of their triangles, and how fine they have to be painted."""
    shapes = [Shape(studio.models, i) for i, surface in enumerate(studio.models.surfaces) if surface.group == group and paintable(surface)]
    found = spots.Spots(shapes, LOOK, at_least=1)
    points, normals = found.on(lambda shape: shape.points), unit(found.on(lambda shape: shape.normals))
    best, count = np.full(len(points), 99, np.float32), np.zeros(len(points), int)
    for seen, size in studio.see(points, normals, np.array([shape.number for shape in shapes])[found.surface]):
        best[seen] = np.minimum(best[seen], size)
        count[seen] += 1
    chosen, goal = {}, FINE.get(group, FINE_ELSE)
    for shape, mine in found.each():
        corners = shape.points[shape.faces]
        areas = area_of(corners)
        triangle, seen, size = found.triangle[mine], best[mine] < COARSEST, best[mine]
        many = np.maximum(np.bincount(triangle, minlength=len(areas)), 1)
        room = (areas / many)[triangle] * seen
        worth = (room / np.maximum(size, 0.3)).sum()
        if room.sum() < LEAST or worth <= chosen.get(shape.key, (0,))[0]:
            continue
        share = np.bincount(triangle, seen, len(areas)) / many
        near = cKDTree(points[mine][seen]).query(points[mine], distance_upper_bound=BESIDE)[0] < BESIDE
        wanted = (np.bincount(triangle, near, len(areas)) > 0) & ((areas < HUGE) | (share > 0.15) | (share * areas > 3e-4))
        # What few photos show lies deep down, where nobody looks closely
        often = np.quantile(count[mine][seen], 0.75)
        fine = COARSER.get(shape.material, 1) * goal * np.clip((10 / often) ** 0.5, 1, 2)
        fine = max(fine, min(0.9 * np.quantile(size[seen], 0.35), 4 * goal))
        chosen[shape.key] = worth, shape, wanted, fine
    return [found[1:] for found in chosen.values()]


def look_for_rust(studio, group):
    """The same for mirroring paint: only where photos from several sides show the colour of rust. All else that they show
    there are mirror images, which move with the camera. Also gives the rusty places."""
    surfaces = studio.models.surfaces
    shapes = [Shape(studio.models, i) for i, surface in enumerate(surfaces) if surface.group == group and surface.material == "paint"]
    if not shapes:
        return [], np.zeros((0, 3))
    found = spots.Spots(shapes, GRAIN)
    points, normals = found.on(lambda shape: shape.points), unit(found.on(lambda shape: shape.normals))
    shown = studio.shown(points, normals, np.array([shape.number for shape in shapes])[found.surface], light.original)
    red, green, blue = (shown.light + 0.002).T
    near = (shown.clear > 3) & (shown.size < 2.5)
    rusty = near & (red > 1.75 * green) & (green > 1.25 * blue) & (red > 0.03)
    count, often = np.bincount(shown.spot, near, shown.many), np.bincount(shown.spot, rusty, shown.many)
    lamps = np.vstack([surface.points for surface in surfaces if surface.material in LAMPS])
    strong = np.bincount(shown.spot, rusty * (red / green), shown.many) > 2.1 * often
    rusty = (often >= 2) & (often > 0.45 * count) & strong & (cKDTree(lamps).query(points)[0] > SPILL)
    tree = cKDTree(points[rusty])
    rusty[rusty] = tree.query_ball_point(points[rusty], 3 * GRAIN, return_length=True) > 5  # not a single one
    result = []
    for shape, mine in found.each():
        wanted = np.bincount(found.triangle[mine], rusty[mine], len(shape.faces)) > 0
        if rusty[mine].sum() * GRAIN**2 > LEAST:
            result.append((shape, wanted, FINE.get(group, FINE_ELSE)))
    return result, points[rusty]


class Canvas:
    """The image of a group: which shape and triangle each pixel is on, and where that is in the car."""

    def __init__(self, shapes, unfolded):
        self.shapes, self.unfolded = shapes, unfolded
        corners = np.cumsum([0] + [len(u.places) for u in unfolded])
        self.starts = np.cumsum([0] + [u.inside for u in unfolded])
        triangles = np.vstack([u.triangles[:u.inside] + start for u, start in zip(unfolded, corners)])
        self.triangle, self.shares = unfold.texels(np.vstack([u.places for u in unfolded]), triangles, SIZE)
        used = self.triangle >= 0
        shape = np.searchsorted(self.starts, self.triangle[used], "right") - 1
        order = np.argsort(shape, kind="stable")
        self.pixels = np.flatnonzero(used)[order]
        self.ends = np.searchsorted(shape[order], np.arange(len(shapes) + 1))
        self.light, self.sure = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE), np.float32)
        self.used = {}  # how many pixels of a shape come from which photo

    def of(self, number):
        """The pixels of a shape, their places in the car and the directions in which the surface faces there."""
        shape, unfolded = self.shapes[number], self.unfolded[number]
        pixels = self.pixels[self.ends[number]:self.ends[number + 1]]
        corners = unfolded.corners[unfolded.triangles[self.triangle.ravel()[pixels] - self.starts[number]]]
        shares = self.shares.reshape(-1, 3)[pixels]
        points, normals = (np.einsum("ij,ijk->ik", shares, values[corners]) for values in (shape.points, shape.normals))
        return pixels, points, unit(normals)


class Ground:
    """Spots on those shapes of a group that have a place in the image and belong to `members`. With `only`, no farther than
    `apart` from these places."""

    def __init__(self, shapes, unfolded, members, apart, only=None):
        points, normals, part = [], [], []
        for number in members:
            shape, laid = shapes[number], unfolded[number]
            faces = shape.faces[laid.kept[:laid.inside]]
            triangle, shares = spots.scatter(shape.points[faces], apart)
            points.append(np.einsum("ij,ijk->ik", shares, shape.points[faces[triangle]]))
            normals.append(np.einsum("ij,ijk->ik", shares, shape.normals[faces[triangle]]))
            part.append(np.full(len(triangle), number))
        points, normals, part = np.vstack(points), unit(np.vstack(normals)), np.concatenate(part)
        good = np.ones(len(points), bool) if only is None else cKDTree(only).query(points)[0] < max(apart, GRAIN)
        self.points, self.normals, self.part, self.apart = points[good], normals[good], part[good], apart
        self.links = choose.neighbours(self.points, self.normals, self.part, 2.8 * apart)


def surround(ground, colour, known):
    """The colour of the spots that have none, from those around them, and how sure it is: less with every step away."""
    links, sure, ring = ground.links, known.astype(np.float32), known.astype(np.float32)
    spread, _ = choose.smooth(links, colour, known, 60)
    for step in range(1, int(4 / 3 * FADE / ground.apart) + 1):
        ring = np.maximum(ring, ((links @ ring) > 0).astype(np.float32))
        sure = np.maximum(sure, ring * max(1 - max(step * ground.apart - FADE / 3, 0) / FADE, 0))
    return np.where(known[:, None], colour, spread), sure


def without_cast(colour):
    """Black, grey and white things without the blue and green that sky and leaves gave them. Warm colours are dirt or rust and
    stay, and so does what is as blue and as light as print."""
    red, green, blue = colour.T
    grey, strong = colour @ choose.GREY, 1 - colour.min(1) / np.maximum(colour.max(1), 1e-6)
    print_ = np.clip((strong - 0.45) / 0.2, 0, 1) * np.clip((grey - 0.03) / 0.03, 0, 1) * (blue > green)
    keep = np.where((green > red) | (blue > red), np.maximum(print_, 0.2), 1)[:, None]
    return grey[:, None] + (colour - grey[:, None]) * keep


def bake(canvas, ground, shown, entry, evened, fine, shots, picture):
    """Paints each pixel of these shapes: with the light of the photos that its nearest spots chose."""
    known = entry >= 0
    photo = np.where(known, shown.photo[entry], -1)
    plain, sure = surround(ground, np.log(evened.usual), known)
    images = lru_cache(PICTURES)(lambda i: light.pyramid(picture(shots[i].time), 4))
    blend = 0.55 * ground.apart
    for i in sorted(np.unique(ground.part), key=lambda i: canvas.shapes[i].points.mean(0)[0]):  # side by side, so that photos can be kept
        pixels, points, normals = canvas.of(i)
        ours = np.flatnonzero(ground.part == i)
        if not len(pixels):
            continue
        # The direction counts too, or the two sides of a sheet would mix
        tree = cKDTree(np.column_stack([ground.points[ours], SIDES * ground.normals[ours]]))
        gap, near = tree.query(np.column_stack([points, SIDES * normals]), k=min(6, len(ours)))
        gap, near = gap.reshape(len(pixels), -1), ours[near.reshape(len(pixels), -1)]
        weight, chosen = np.exp(-0.5 * (gap**2 - gap[:, :1] ** 2) / blend**2), photo[near]
        weight /= weight.sum(1, keepdims=True)
        wide = np.exp(-0.5 * (gap / ground.apart) ** 2) + 1e-9
        wide /= wide.sum(1, keepdims=True)
        total = (weight * (chosen < 0)).sum(1)[:, None]
        colour, used = np.einsum("ij,ijk->ik", wide, plain[near]) * total, np.zeros(shown.photos)
        for j in np.unique(chosen[chosen >= 0]):
            share = (weight * (chosen == j)).sum(1)
            here = np.flatnonzero(share > 0.01)
            entries = shown.find(near[here], j)
            close = wide[here] * (entries >= 0) + 1e-9 * (chosen[here] == j)
            change, haze = (np.einsum("ij,ijk->ik", close, values[entries]) / close.sum(1)[:, None] for values in (evened.change, evened.haze))
            place, depth = shots[j].project(points[here])
            found = light.sample_at(images(j), place, np.log2(fine[i] / (1000 * depth / shots[j].focal)), cv2.INTER_CUBIC)
            found = np.maximum(found, 0) * np.exp(change)
            colour[here] += share[here, None] * np.log(np.maximum(found - haze, 0.3 * found) + choose.DARK)
            total[here] += share[here, None]
            used[j] = share.sum()
        colour = np.maximum(np.exp(colour / total) - choose.DARK, 0)
        canvas.light.reshape(-1, 3)[pixels] = colour if COLOURED.search(canvas.shapes[i].material) else without_cast(colour)
        canvas.sure.ravel()[pixels] = np.einsum("ij,ij->i", wide, sure[near]) * np.clip(2.5 - gap[:, 0] / ground.apart, 0, 1)
        canvas.used[i] = used


def beyond(canvas):
    """Carries what is on the pieces on into the space between them, so that nothing else shines in at their edges."""
    outside = (canvas.triangle < 0).astype(np.uint8)
    _, label = cv2.distanceTransformWithLabels(outside, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    source = np.zeros(label.max() + 1, np.int64)
    inside = np.flatnonzero(outside.ravel() == 0)
    source[label.ravel()[inside]] = inside
    nearest = source[label.ravel()]
    lights, sure = canvas.light.reshape(-1, 3)[nearest].reshape(canvas.light.shape), canvas.sure.ravel()[nearest].reshape(canvas.sure.shape)
    for laid in canvas.unfolded:  # the empty spot, where all other triangles are
        if laid.inside < len(laid.triangles):
            x, y = laid.places[laid.triangles[-1, 0]].astype(int)
            here = np.s_[y - unfold.EMPTY // 2 - 2:y + unfold.EMPTY // 2 + 2, x - unfold.EMPTY // 2 - 2:x + unfold.EMPTY // 2 + 2]
            lights[here], sure[here] = 0.1, 0
    return lights, sure


def code(colour):
    """A colour as in web pages, from its light."""
    return "#" + "".join(f"{round(float(level)):02x}" for level in light.screen(colour))


def describe(canvas, glb, fine, shots):
    """What the description says about each part."""
    entries = {}
    for i, shape in enumerate(canvas.shapes):
        pixels = canvas.of(i)[0]
        sure, used = canvas.sure.ravel()[pixels], canvas.used.get(i, np.zeros(len(shots)))
        painted = canvas.light.reshape(-1, 3)[pixels[sure > 0.9]]
        entries[shape.key] = shape.material, float(sure.sum()) * fine[i] ** 2 / 1e6, used * fine[i] ** 2, code(np.median(painted, axis=0)) if len(painted) > 20 else None
    parts, places = {}, glb.places()
    for number, node in enumerate(glb.scene["nodes"]):
        if "mesh" not in node:
            continue
        sets = glb.scene["meshes"][node["mesh"]]["primitives"]
        mine = [entries[node["mesh"], i] for i in range(len(sets)) if (node["mesh"], i) in entries]
        if not mine:
            continue
        whole = sum(area_of(glb.array(one["attributes"]["POSITION"])[glb.array(one["indices"]).reshape(-1, 3)] @ places[number][:3, :3].T).sum() for one in sets)
        used = sum(used for _, _, used, _ in mine)
        parts[node["name"]] = {"seen": round(min(sum(area for _, area, _, _ in mine) / whole, 1), 2)}
        colours = {material: colour for material, _, _, colour in mine if colour}
        if colours:
            parts[node["name"]].update({"color": next(iter(colours.values()))} if len(sets) == 1 else {"colors": colours})
        parts[node["name"]]["photos"] = [shots[j].time for j in np.argsort(-used) if used[j] >= 0.03 * max(used.sum(), 1e-9)]
    return parts


def write(canvas, path):
    """Saves the image, as good as it gets in BYTES. The colours under a clear alpha are kept too."""
    lights, sure = beyond(canvas)
    image = Image.fromarray(np.dstack([light.screen(lights), 255 * sure]).round().astype(np.uint8), "RGBA")
    for quality in range(92, 30, -6):
        image.save(path, quality=quality, alpha_quality=80, method=5, exact=True)
        if path.stat().st_size <= BYTES:
            break
    return quality


def kept(name, sources, make):
    """The result of a step, from the file in which an interrupted run with the same sources left it."""
    folder, mark = car.WORK / "steps", hashlib.sha256(b"".join(path.read_bytes() for path in sources)).hexdigest()[:12]
    path = folder / f"{name}-{mark}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{name}-*.pkl"):
        old.unlink()
    result = make()
    path.write_bytes(pickle.dumps(result))
    return result


def paint(group, shots):
    if not fit.load(group):
        say(f"{group}: looking how its parts lie in the photos")
        fit.fit_group(group, shots, say)
    say(f"{group}: looking for what the photos show")
    model = car.model_file(group)
    source, studio = hashlib.sha256(model.read_bytes()).hexdigest(), Studio(shots)
    sources = [model, cameras.FILE, *sorted(fit.FOLDER.glob("*.npz")), car.here / "photos.json", *(car.here / f"{name}.py" for name in ("car", "light", "paint", "seen", "spots", "unfold"))]
    copies = [light.flat_file(shot.time) for shot in shots if light.flat_file(shot.time).exists()]
    found = kept(f"{group}-shapes", sources, lambda: look(studio, group))
    rusty, places = kept(f"{group}-rust", sources, lambda: look_for_rust(studio, group))
    plain, found = len(found), found + rusty
    shapes = [shape for shape, _, _ in found]
    laid, shrink = kept(f"{group}-places", sources, lambda: unfold.unfold([(shape.true * 1000, shape.normals, shape.faces, wanted, fine) for shape, wanted, fine in found], SIZE, say))
    fine = [goal / shrink for _, _, goal in found]
    canvas, apart = Canvas(shapes, laid), APART * FINE.get(group, FINE_ELSE) / 1000
    for name, members, only, picture in (("all", range(plain), None, light.picture), ("worn", range(plain, len(found)), places, light.original)):
        if not members:
            continue
        ground = Ground(shapes, laid, members, apart, only)
        surface = np.array([shape.number for shape in shapes])[ground.part]
        shown = kept(f"{group}-{name}", sources + copies, lambda: studio.shown(ground.points, ground.normals, surface, picture))
        say(f"{len(members)} shapes ({name}), {len(shown.spot)} looks at {len(ground.points)} spots")
        evened = choose.Evened(shown, ground)
        if name == "worn":
            evened.brighten(RUST)
        cost = choose.costs(shown, ground, evened, np.array(fine)[ground.part])
        entry = choose.pick(shown, ground.links, cost)
        entry[~evened.known | (cost[entry] > choose.TOO_BAD)] = -1
        say("chose the photos")
        bake(canvas, ground, shown, entry, evened, fine, shots, picture)
        say("painted")
    if hashlib.sha256(model.read_bytes()).hexdigest() != source:
        return say(f"{group}: its models have changed meanwhile, so run this again")
    OUT.mkdir(parents=True, exist_ok=True)
    glb = Glb(model)
    parts = describe(canvas, glb, fine, studio.shots)
    quality = write(canvas, OUT / f"{group}.webp")
    glb.save(OUT / f"{group}.glb", {shape.key: (u.corners, u.triangles, u.places / SIZE) for shape, u in zip(shapes, laid)})
    (OUT / f"{group}.json").write_text(json.dumps({"source": source, "texel": round(min(fine), 2), "parts": parts}, indent=1))
    say(f"{group}: {len(parts)} parts, {(OUT / f'{group}.webp').stat().st_size / 1e6:.1f} MB at quality {quality}")


def changed(group):
    """Whether a group's models differ from those that were painted, or one of its photos has a newer copy without light."""
    description = OUT / f"{group}.json"
    if not description.exists():
        return True
    result, painted = json.loads(description.read_text()), description.stat().st_mtime
    copies = [light.flat_file(time) for part in result["parts"].values() for time in part.get("photos", [])]
    newer = any(copy.exists() and copy.stat().st_mtime > painted for copy in copies)
    return newer or result["source"] != hashlib.sha256(car.model_file(group).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("groups", nargs="*", help="all that have changed, if none is given")
    groups = parser.parse_args().groups or [group for group in car.GROUPS if changed(group)]
    if not groups:
        return print("Nothing has changed.")
    if not cameras.FILE.exists():
        subprocess.run([sys.executable, car.here / "cameras.py"], check=True)
    shots = list(cameras.load().values())
    for group in groups:
        paint(group, shots)


if __name__ == "__main__":
    main()
