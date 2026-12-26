"""Paints the owner's photos onto the 3D parts of the car.

  tools/heavy python tools/paint/paint.py                 every group whose model has changed since it was painted
  tools/heavy python tools/paint/paint.py engine body     these groups, in any case

Writes into models/painted/, for each group:

  <group>.glb    a copy of its models in which what photos show has places in an image (TEXCOORD_0, from its top left)
  <group>.webp   that image. Its alpha says how sure the colour is: 0 is where no photo shows the surface
  <group>.json   which models were painted ("source", a sha256), how fine the image is ("texel", in millimetres per pixel),
                 and for each part how much of its surface is painted, its typical colour, and from which photos it comes
"""
import argparse
import hashlib
import json
import pickle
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
COARSEST = 4  # millimetres per pixel of a photo; what is seen worse is not seen
LOOK, SPOT = 0.003, 0.0025  # metres between the spots with which surfaces are looked for, and between those that get a photo
LEAST = 1e-4  # square metres of a shape that have to be seen for it to be painted
BESIDE = 0.005  # metres around what is seen that get a place in the image too
REACH = 0.007  # metres to the farthest neighbour of a spot
SIDES, BLEND = 0.006, 0.0014  # metres that opposite directions count for, and over which two photos blend
FADE = 0.012  # metres beside the painted surface over which the paint fades out
PICTURES = 12  # photos that are kept in memory
BRIGHTER = 1.25  # so that white print is about as white as in the photos
QUALITY = 93

started = clock.time()


def say(text):
    print(f"{clock.time() - started:5.0f} s  {text}", flush=True)


class Shape:
    """A set of triangles that equal parts share, on the one of these parts that the photos show best. `points` are where the
    photos show it, `true` where the model has it."""

    def __init__(self, surface, shift):
        self.key, self.node, self.material = surface.shape, surface.node, surface.material
        self.true, self.points, self.normals, self.faces = surface.points, surface.points + shift, surface.normals, surface.faces


def unit(ways):
    return ways / np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)


def area_of(corners):
    return np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2


def look(models, group, shots, views):
    """The shapes of a group that photos show, which of their triangles, and how fine they have to be painted."""
    shapes = [Shape(surface, models.shift[id(surface)]) for surface in models.surfaces if surface.group == group and surface.material not in car.MIRRORS]
    found = spots.Spots(shapes, LOOK, at_least=1)
    points, normals = found.on(lambda shape: shape.points), unit(found.on(lambda shape: shape.normals))
    best, count = np.full(len(points), 99, np.float32), np.zeros(len(points), int)
    for seen, size in spots.in_parallel(lambda i: see(views[i], shots[i], points, normals, steep=0.2), range(len(shots))):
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
        gap, _ = cKDTree(points[mine][seen]).query(corners.mean(1))
        wanted = np.where(areas < 1e-4, gap < BESIDE, (share > 0.15) | (share * areas > 6e-4))
        # What few photos show lies deep down, where nobody looks closely
        often = np.quantile(count[mine][seen], 0.75)
        fine = max(goal * np.clip((10 / often) ** 0.5, 1, 2), min(0.9 * np.quantile(size[seen], 0.35), 4 * goal))
        chosen[shape.key] = worth, shape, wanted, fine
    return [found[1:] for found in chosen.values()]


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

    def of(self, number):
        """The pixels of a shape, their places in the car and the directions in which the surface faces there."""
        shape, unfolded = self.shapes[number], self.unfolded[number]
        pixels = self.pixels[self.ends[number]:self.ends[number + 1]]
        corners = unfolded.corners[unfolded.triangles[self.triangle.ravel()[pixels] - self.starts[number]]]
        shares = self.shares.reshape(-1, 3)[pixels]
        points, normals = (np.einsum("ij,ijk->ik", shares, values[corners]) for values in (shape.points, shape.normals))
        return pixels, points, unit(normals)


class Ground:
    """The spots on the shapes of a group that have a place in the image."""

    def __init__(self, shapes, unfolded):
        points, normals, part = [], [], []
        for number, (shape, laid) in enumerate(zip(shapes, unfolded)):
            faces = shape.faces[laid.kept[:laid.inside]]
            triangle, shares = spots.scatter(shape.points[faces], SPOT)
            points.append(np.einsum("ij,ijk->ik", shares, shape.points[faces[triangle]]))
            normals.append(np.einsum("ij,ijk->ik", shares, shape.normals[faces[triangle]]))
            part.append(np.full(len(triangle), number))
        self.points, self.normals, self.part = np.vstack(points), unit(np.vstack(normals)), np.concatenate(part)
        self.links = choose.neighbours(self.points, self.normals, self.part, REACH)


def surround(ground, colour, known):
    """The colour of the spots that have none, from those around them, and how sure it is: less with every step away."""
    links, sure, ring = ground.links, known.astype(np.float32), known.astype(np.float32)
    spread, _ = choose.smooth(links, colour, known, 60)
    for step in range(1, int(FADE / SPOT) + 2):
        ring = np.maximum(ring, ((links @ ring) > 0).astype(np.float32))
        sure = np.maximum(sure, ring * max(1 - max(step * SPOT - FADE / 3, 0) / FADE, 0))
    return np.where(known[:, None], colour, spread), sure


def bake(canvas, ground, shown, entry, evened, fine, shots):
    """The image: the light of each pixel, taken from the photos that its nearest spots chose, and how sure it is. Also how much
    of each shape comes from which photo."""
    known = entry >= 0
    photo = np.where(known, shown.photo[entry], -1)
    plain, sure = surround(ground, np.log(evened.usual), known)
    lights, sureness = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE), np.float32)
    number = np.full((shown.many, shown.photos), -1, np.int32)
    number[shown.spot, shown.photo] = np.arange(len(shown.spot))
    images = lru_cache(PICTURES)(lambda i: light.pyramid(light.picture(shots[i].time), 4))
    used = np.zeros((len(canvas.shapes), shown.photos))
    for i in np.argsort([shape.points.mean(0)[0] for shape in canvas.shapes]):  # side by side, so that photos can be kept
        pixels, points, normals = canvas.of(i)
        ours = np.flatnonzero(ground.part == i)
        if not len(ours) or not len(pixels):
            continue
        # The direction counts too, or the two sides of a sheet would mix
        tree = cKDTree(np.column_stack([ground.points[ours], SIDES * ground.normals[ours]]))
        gap, near = tree.query(np.column_stack([points, SIDES * normals]), k=min(6, len(ours)))
        gap, near = gap.reshape(len(pixels), -1), ours[near.reshape(len(pixels), -1)]
        weight, chosen = np.exp(-0.5 * (gap**2 - gap[:, :1] ** 2) / BLEND**2), photo[near]
        weight /= weight.sum(1, keepdims=True)
        wide = np.exp(-0.5 * (gap / SPOT) ** 2) + 1e-9
        wide /= wide.sum(1, keepdims=True)
        missing = (weight * (chosen < 0)).sum(1)[:, None]
        colour = np.einsum("ij,ijk->ik", wide, plain[near]) * missing
        for j in np.unique(chosen[chosen >= 0]):
            share = (weight * (chosen == j)).sum(1)
            here = np.flatnonzero(share > 0.01)
            entries = number[near[here], j]
            close = wide[here] * (entries >= 0) + 1e-9 * (chosen[here] == j)
            change, haze = (np.einsum("ij,ijk->ik", close, values[entries]) / close.sum(1)[:, None] for values in (evened.change, evened.haze))
            place, depth = shots[j].project(points[here])
            found = light.sample_at(images(j), place, np.log2(fine[i] / (1000 * depth / shots[j].focal)), cv2.INTER_CUBIC)
            found = np.maximum(found, 0) * np.exp(change)
            colour[here] += share[here, None] * np.log(np.maximum(found - haze, 0.3 * found) + choose.DARK)
            missing[here] += share[here, None]
            used[i, j] += share.sum()
        lights.reshape(-1, 3)[pixels] = np.maximum(np.exp(colour / missing) - choose.DARK, 0)
        sureness.ravel()[pixels] = np.einsum("ij,ij->i", wide, sure[near])
    return lights, sureness, used


def beyond(canvas, *images):
    """Carries what is on the pieces on into the space between them, so that nothing else shines in at their edges."""
    outside = (canvas.triangle < 0).astype(np.uint8)
    _, label = cv2.distanceTransformWithLabels(outside, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    source = np.zeros(label.max() + 1, np.int64)
    inside = np.flatnonzero(outside.ravel() == 0)
    source[label.ravel()[inside]] = inside
    nearest = source[label.ravel()]
    return [image.reshape(SIZE * SIZE, -1)[nearest].reshape(image.shape) for image in images]


def code(colour):
    """A colour as in web pages, from its light."""
    return "#" + "".join(f"{round(float(level)):02x}" for level in light.screen(colour))


def describe(canvas, lights, sureness, used, fine, shots):
    """What the description says about each shape."""
    entries = {}
    for i, shape in enumerate(canvas.shapes):
        pixels = canvas.of(i)[0]
        sure, whole = sureness.ravel()[pixels], area_of(shape.true[shape.faces]).sum() * 1e6
        painted = lights.reshape(-1, 3)[pixels[sure > 0.9]]
        share = used[i] / max(used[i].sum(), 1)
        entries[shape.key] = {
            "seen": round(min(float(sure.sum()) * fine[i] ** 2 / whole, 1), 2),
            **({"color": code(np.median(painted, axis=0))} if len(painted) else {}),
            "photos": [shots[j].time for j in np.argsort(-share) if share[j] >= 0.03],
        }
    return entries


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


def gather(group, models, shots, views):
    """The shapes to paint, their places in the image, and what the photos show of them."""
    found = look(models, group, shots, views)
    shapes = [shape for shape, _, _ in found]
    laid, shrink = unfold.unfold([(shape.true * 1000, shape.normals, shape.faces, wanted, fine) for shape, wanted, fine in found], SIZE, say)
    ground = Ground(shapes, laid)
    names = {}
    owner = np.array([names.setdefault((surface.group, surface.node), len(names)) for surface in models.surfaces] + [-1])
    return shapes, laid, [fine / shrink for _, _, fine in found], ground, Shown(shots, views, ground.points, ground.normals, owner)


def paint(group, models, shots, views):
    say(f"{group}: looking for what the photos show")
    model = car.model_file(group)
    source = hashlib.sha256(model.read_bytes()).hexdigest()
    code_ = [car.here / f"{name}.py" for name in ("car", "light", "seen", "spots", "unfold")]
    sources = [model, cameras.FILE, car.WORK / "fit.npz", *sorted(light.FLAT.glob("*.jpg")), *code_]
    shapes, laid, fine, ground, shown = kept(group, sources, lambda: gather(group, models, shots, views))
    say(f"{len(shapes)} shapes, {len(shown.spot)} looks at {len(ground.points)} spots")
    evened = choose.Evened(shown, ground)
    say("evened out the light")
    cost = choose.costs(shown, ground, evened, np.array(fine)[ground.part])
    entry = choose.pick(shown, ground.links, cost)
    entry[~evened.known | (cost[entry] > choose.TOO_BAD)] = -1
    say("chose the photos")
    canvas = Canvas(shapes, laid)
    lights, sureness, used = bake(canvas, ground, shown, entry, evened, fine, shots)
    lights *= BRIGHTER
    say("painted")
    entries = describe(canvas, lights, sureness, used, fine, shots)
    lights, sureness = beyond(canvas, lights, sureness)
    pixels = np.dstack([light.screen(lights), 255 * sureness]).round().astype(np.uint8)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(OUT / f"{group}.webp", quality=QUALITY, method=5, exact=True)
    glb = Glb(model)
    glb.save(OUT / f"{group}.glb", {shape.key: (u.corners, u.triangles, u.places / SIZE) for shape, u in zip(shapes, laid)})
    parts = {}
    for node in glb.scene["nodes"]:
        mine = [entries[node["mesh"], i] for i in range(len(glb.scene["meshes"][node["mesh"]]["primitives"])) if (node["mesh"], i) in entries] if "mesh" in node else []
        if mine:
            parts[node["name"]] = max(mine, key=lambda entry: entry["seen"])
    result = {"source": source, "texel": round(min(fine), 2), "parts": parts}
    (OUT / f"{group}.json").write_text(json.dumps(result, indent=1))
    say(f"{group}: {len(parts)} parts, {(OUT / f'{group}.webp').stat().st_size / 1e6:.1f} MB")


def changed(group):
    """Whether the models of a group differ from those that were painted."""
    description = OUT / f"{group}.json"
    return not description.exists() or json.loads(description.read_text())["source"] != hashlib.sha256(car.model_file(group).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("groups", nargs="*", help="all that have changed, if none is given")
    groups = parser.parse_args().groups or [group for group in car.GROUPS if changed(group)]
    shots = list(cameras.load().values())
    models = fit.shifted(car.Car(), fit.Fit.load(car.WORK / "fit.npz"))
    views = [models.seen_by(shot) for shot in shots]
    for group in groups:
        paint(group, models, shots, views)


if __name__ == "__main__":
    main()
