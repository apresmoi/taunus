"""On this Mac, before and after flat.py: makes photos-flat/, the photos without light, shadows and shine.

  flatten.py pack <folder> [times]               copies of the photos for Colab, without any metadata, as photos-*.tar
  flatten.py finish [times] [--missing]          photos-flat/<time>.jpg from flat.py's colours in photos-flat/model/
  flatten.py sheet out.jpg 151046 151103 ...     photos next to their flat copies
  flatten.py part out.jpg systems/radiator-cap   one part of the car cut out of the photos that show it best

flat.py knows the colours, but blurs fine print, and gives the same thing another brightness in each photo. So "finish"

1. finds the spots of the car that several photos show, with the 3D parts in models/ and the cameras in cars/<id>/paint/,
   and makes them equal;
2. sets the brightness by what is known: the white of the battery's label and black rubber;
3. brings the fine detail back from the photo, but not the edges of shadows and highlights that flat.py removed.

It always compares all photos in photos-flat/model/, also if only some are to be written. A photo whose camera is not
known can't be compared and keeps the brightness that flat.py gave it. Takes 15 minutes for all photos and 3 GB of
memory: run it through tools/heavy. Needs what tools/requirements.txt lists.
"""
import argparse
import io
import json
import re
import struct
import sys
import tarfile
import time
from itertools import chain
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from trimesh.ray.ray_pyembree import RayMeshIntersector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from places import FLAT, MINE, MODELS, MORE_PHOTOS, ORIGINALS
sys.path.insert(0, str(MODELS))
from photos import EXIF, TIMES, TURNS, ZOOM, Photo  # noqa: E402

flat = FLAT
originals = {file.stem[9:]: file for file in sorted([*ORIGINALS.glob("20261224_*.jpg"), *MORE_PHOTOS.glob("*.jpg")])}
STEP = 8  # pixels between the places at which photos are compared
SPOT = 0.015  # metres: the size of a spot of the car
DARK = 0.004  # added before taking logarithms, so that black stays finite
CONTRAST, BRIGHTER, LIFT, LIFTED = 1.1, 2.15, 0.013, 0.06  # the brightness, see curve()
# Chrome and lamp glass have no colour that flat.py could see: part, material in models/, the colour to use, and how
# many metres wide it is at least
MIRRORS = (
    ("bumper", "chrom", (0.4, 0.4, 0.4), 0.015), ("timing-cover", "chrom", (0.4, 0.4, 0.4), 0.02),
    ("headlamp", "clear", (0.45, 0.45, 0.45), 0.02), ("fog-lamp", "yellow", (0.6, 0.42, 0.05), 0.02),
)
# The models that show the car as it stood there. Some of their parts are simple versions of what another has in full.
GROUPS = ("body", "engine", "accessories", "systems", "front", "drivetrain", "inside", "structure", "wiring")
SIMPLE = "engine/(crankshaft-pulley|pulley-bolt|distributor|oil-filter)|body/(boot-well|hood-rod)"
# In the photos of the inside one looks through the glass and the open door on the passenger's side
AWAY = "windscreen|rear-window|rear-side-window|-door-window|passenger-door|door-passenger|" \
       "inside/(door-(trim|rail|armrest|inside|speaker|latch|lock)|window-).*-right"
HOOD_SHUT = "162150"  # the hood stood open until then
DOOR_OPEN = "162234", "162251"  # from the first to the last photo of the open door, which can't be compared with the models
# Where each photo was taken. These cameras are sharper than those in models/, because each has a lens of its own.
CAMERAS = json.loads((MINE / "paint/cameras.json").read_text())["cameras"]


def linear(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4).astype(np.float32)


def srgb(light):
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * np.maximum(light, 0.0031308) ** (1 / 2.4) - 0.055)


LEVELS = np.log(linear(np.arange(256) / 255) + DARK).astype(np.float32)


def read_model(time_):
    """The logarithm of flat.py's colours."""
    value = np.asarray(Image.open(flat / "model" / f"{time_}.jpg"), np.float32) / 255
    return np.log(np.expm1(value * np.log(501)) / 500 + DARK).astype(np.float32)


def resized(x, size):
    out = cv2.resize(x, size, interpolation=cv2.INTER_AREA if size[0] < x.shape[1] else cv2.INTER_CUBIC)
    return out if out.ndim == x.ndim else out[..., None]


def around(x, reach):
    """The average over the square around each pixel."""
    mean = cv2.blur(x, (2 * reach + 1, 2 * reach + 1))
    return mean if mean.ndim == x.ndim else mean[..., None]


def grey(x):
    return x.mean(-1, keepdims=True)


def ramp(x, low, high):
    """0 below `low`, 1 above `high`, smooth between."""
    x = ((x - low) / (high - low)).clip(0, 1)
    return x * x * (3 - 2 * x)


class Unplaced(Photo):
    """A photo whose camera is not known, seen through the phone's usual lens."""

    def __init__(self, time_):
        exif = Image.open(originals[time_]).getexif()
        assert exif.get_ifd(EXIF).get(ZOOM, 1) == 1
        self.time, self.area, self.focal = time_, None, 2174.0
        self.width, self.height = (3131, 1464) if abs(TURNS[exif.get(274, 1)][0]) != 90 else (1464, 3131)


def opened(time_):
    return Photo(time_) if time_ in TIMES else Unplaced(time_)


def sight(photo, pixels):
    """The place of the camera, and the directions in which these pixels look."""
    if photo.time not in CAMERAS:
        return photo.ray(pixels)
    camera = CAMERAS[photo.time]
    ways = np.column_stack([(pixels - camera["middle"]) / camera["focal"], np.ones(len(pixels))]) @ np.array(camera["turn"])
    return np.array(camera["position"]), ways / np.linalg.norm(ways, axis=1, keepdims=True)


# 1. The same spot, the same colour

class Car:
    """Tells which part each place of a photo shows, and where on the car that is."""

    def __init__(self):
        corners, faces, owners, mirrors, self.names, count = [], [], [], [], [], 0
        for group in GROUPS:
            scene = trimesh.load(next((MODELS / group).glob("*.glb")))
            for node in sorted(scene.graph.nodes_geometry):
                place, shape = scene.graph[node]
                mesh = scene.geometry[shape]
                corners.append(trimesh.transform_points(mesh.vertices, place))
                faces.append(mesh.faces + count)
                owners.append(np.full(len(mesh.faces), len(self.names)))
                material = str(getattr(mesh.visual.material, "name", ""))
                kinds = [i for i, (part, word, *_) in enumerate(MIRRORS, 1) if part in node and material.startswith(word)]
                mirrors.append(np.full(len(mesh.faces), kinds[0] if kinds else 0))
                self.names.append(f"{group}/{node}")
                count += len(mesh.vertices)
        self.faces, self.owners, self.mirrors = np.vstack(faces), np.concatenate(owners), np.concatenate(mirrors)
        self.shut = np.vstack(corners)
        header = (MODELS / "body/taunus-coupe.glb").read_bytes()
        nodes = json.loads(header[20:20 + struct.unpack("<I", header[12:16])[0]])["nodes"]
        hinge = next(node["extras"]["hinge"] for node in nodes if node.get("name") == "hood")
        turn = trimesh.transformations.rotation_matrix(np.radians(hinge["open"]), hinge["axis"], hinge["point"])
        hood = re.compile(r"body/hood(_\d+)?$")
        self.open = np.vstack([trimesh.transform_points(c, turn) if hood.match(name) else c for name, c in zip(self.names, corners)])
        self.ready = {}

    def hits(self, photo, step):
        """Where the lines of sight from every `step` pixels of a photo meet the car."""
        state = photo.area == "Inside", photo.time < HOOD_SHUT
        if state not in self.ready:
            away = re.compile(f"{SIMPLE}|{AWAY}" if state[0] else SIMPLE)
            there = np.array([not away.search(name) for name in self.names])[self.owners]
            mesh = trimesh.Trimesh(self.open if state[1] else self.shut, self.faces[there], process=False)
            self.ready = {state: (RayMeshIntersector(mesh), self.owners[there], self.mirrors[there], mesh.face_normals)}
        rays, owners, mirrors, facing = self.ready[state]
        shape = photo.height // step, photo.width // step
        y, x = (np.indices(shape).reshape(2, -1) + 0.5) * step
        start, ways = sight(photo, np.column_stack([x, y]))
        # Nothing was closer than 7 cm. Right under the hood the camera would be a centimetre inside its skin.
        places, line, face = rays.intersects_location(start + 0.04 * ways, ways, multiple_hits=False)
        far = np.linalg.norm(places - start, axis=1)
        return shape, line, places, far, np.abs((facing[face] * ways[line]).sum(1)), owners[face], mirrors[face]

    def seen(self, photo):
        """For a grid of places in the photo: the part (-1: none), the spot, how far this can be trusted, and
        how many metres of the car lie between two places."""
        shape, line, places, distance, facing, owners, _ = self.hits(photo, STEP)
        places_seen = shape[0] * shape[1]
        part, spot = np.full(places_seen, -1), np.zeros(places_seen, np.int64)
        far, straight = np.zeros(places_seen, np.float32), np.zeros(places_seen, np.float32)
        part[line], far[line], straight[line] = owners, distance, facing
        cube = np.floor(places / SPOT).astype(np.int64) + 512
        spot[line] = owners << 33 | cube[:, 0] << 22 | cube[:, 1] << 11 | cube[:, 2]
        part, spot, far, straight = (values.reshape(shape) for values in (part, spot, far, straight))
        # The models are right to 3-5 mm, so places near an edge may show the neighbour.
        edge = np.zeros(shape, bool)
        for axis in (0, 1):
            change = (np.diff(part, axis=axis) != 0) | (np.abs(np.diff(far, axis=axis)) > 0.02)
            edge |= np.insert(change, 0, False, axis=axis)
        inside = cv2.distanceTransform(1 - edge.astype(np.uint8), cv2.DIST_L2, 5) >= 2
        trust = straight * np.clip(0.7 / far.clip(0.01), 0.15, 1.5) * (inside & (part >= 0) & (straight > 0.18))
        apart = STEP * np.median(far[trust > 0]) / photo.focal if trust.any() else 1.0
        return part.astype(np.int16), spot, trust.astype(np.float32), apart

    def mirror(self, photo):
        """Which places, on a grid of 2 pixels, are a mirror or lamp glass: their number in MIRRORS, or 0. And how many
        of these places there are to a metre, for each number."""
        none = np.zeros((photo.height // 2, photo.width // 2), np.uint8), {}
        # No camera, or one not good enough for the narrow view past the sump, or a door in between
        if photo.area in (None, "Underneath") or DOOR_OPEN[0] <= photo.time <= DOOR_OPEN[1]:
            return none
        for step in (16, 2):  # most photos show none, which the coarse look finds out quickly
            shape, line, _, far, _, _, mirrors = self.hits(photo, step)
            kinds = np.zeros(shape, np.uint8)
            kinds.flat[line] = mirrors
            if not kinds.any():
                return none
        return kinds, {number: photo.focal / 2 / np.median(far[mirrors == number]) for number in np.unique(mirrors) if number}


def spread(rest, trust, colours, part, reach, alike, few):
    """`rest` averaged over neighbours of the same colour and part. Where there are few of them it fades to nothing."""
    height, width = part.shape
    total, weights = np.zeros_like(rest), np.full((height, width), few, np.float32)
    for dy in range(-2 * reach, 2 * reach + 1, max(1, reach // 4)):
        for dx in range(-2 * reach, 2 * reach + 1, max(1, reach // 4)):
            near = np.exp(-(dx * dx + dy * dy) / (2 * reach * reach))
            if near < 0.02:
                continue
            here = slice(max(0, -dy), height - max(0, dy)), slice(max(0, -dx), width - max(0, dx))
            there = slice(max(0, dy), height + min(0, dy)), slice(max(0, dx), width + min(0, dx))
            weight = near * trust[there] * np.where(part[here] == part[there], 1, 0.15)
            weight = weight * np.exp(-((colours[here] - colours[there]) ** 2).sum(-1) / (2 * alike ** 2))
            total[here] += weight[..., None] * rest[there]
            weights[here] += weight
    return total / weights[..., None]


def agree(times, car):
    """What has to be added to the logarithm of each photo's colours, on its grid, to make the photos agree."""
    grids, spots, values, weights, owners = {}, [], [], [], []
    for number, time_ in enumerate(times):
        part, spot, trust, apart = car.seen(Photo(time_))
        colours = read_model(time_)
        light = grey(colours)
        uneven = around(light * light, 6) - around(light, 6) ** 2  # print and edges are no good for comparing
        colours, uneven = (resized(x, part.shape[::-1]) for x in (colours, uneven))
        trust *= np.exp(-uneven[..., 0].clip(0) / 0.06)
        grids[time_] = colours, part, spot, trust, apart
        used = trust > 0.02
        found, place = np.unique(spot[used], return_inverse=True)
        weight = np.bincount(place, trust[used])
        spots.append(found)
        weights.append(np.minimum(weight, 6))
        values.append(np.column_stack([np.bincount(place, trust[used] * c) / weight for c in colours[used].T]))
        owners.append(np.full(len(found), number))
    spots, values, weights, owners = map(np.concatenate, (spots, values, weights, owners))
    spots, place, count = np.unique(spots, return_inverse=True, return_counts=True)
    weights = weights * (count[place] > 1)

    # One gain per photo and one colour per spot, with less and less weight on what doesn't fit
    gains, weight = np.zeros((len(times), 3)), weights
    for _ in range(40):
        agreed = np.column_stack([np.bincount(place, weight * c, len(spots)) for c in (values - gains[owners]).T])
        agreed /= np.bincount(place, weight, len(spots))[:, None] + 1e-9
        gains = np.column_stack([np.bincount(owners, weight * c, len(times)) for c in (values - agreed[place]).T])
        gains /= np.bincount(owners, weight, len(times))[:, None] + 20  # who shares little keeps the model's brightness
        misses = np.sqrt(((values - gains[owners] - agreed[place]) ** 2).mean(1))
        weight = weights / np.maximum(misses, 0.08)
    print(f"{(count > 1).sum()} spots in several photos, {np.median(misses[count[place] > 1]):.1%} apart after the gains")

    # What is left is evened out inside each photo, first over 20 cm of the car, then over 8 cm. Smaller differences
    # are stains, or come from a camera that is a little off.
    for time_, gain in zip(times, gains):
        colours, part, spot, trust, apart = grids.pop(time_)
        colours = (colours - gain).astype(np.float32)
        known = np.minimum(np.searchsorted(spots, spot), len(spots) - 1)
        shared = (spots[known] == spot) & (count[known] > 1) & (trust > 0.02)
        rest = np.where(shared[..., None], agreed[known] - colours, 0).clip(-1.2, 1.2).astype(np.float32)
        firm = trust * shared * np.minimum(count[known] - 1, 6) / 3 / (1 + (2 * np.abs(rest).mean(-1)) ** 2)
        firm = firm.astype(np.float32)
        change, tint, brighter = np.zeros_like(rest), np.zeros_like(rest), grey(rest)
        far, near = (int(np.clip(metres / apart, 4, 60)) for metres in (0.2, 0.08))
        for reach, alike, few in ((far, 1.2, 4), (near, 0.6, 2)):
            change += spread(brighter - change, firm, colours, part, reach, alike, few)
        # A tint is only shared by places of the same colour, or the blue lid would paint over its rust.
        for reach, alike, few in ((far, 0.3, 6), (near, 0.25, 2)):
            tint += spread(rest - brighter - tint, firm, colours, part, reach, alike, few)
        yield time_, (change + tint - gain).astype(np.float32)


# 2. The brightness

def curve(colours):
    """Sets the brightness, on logarithms. The model sees white and black a little too alike: with CONTRAST and BRIGHTER
    the white of the battery's label comes out at 71 % in the middle of the 21 photos that show it (it should be about
    75 %), clean rubber at 4 to 5 %, and the dusty hoses at 6 to 17 %. It sees shiny black things too dark: LIFT brings
    back a little, so that black plastic and leather reflect 2 to 3 %. Nothing gets brighter than 90 %. This also takes
    out the chance colours of what is almost black."""
    # Large areas and strong edges, without the small detail, which is to stay as it is
    light = grey(colours)
    middle = around(light, 10)
    varied = around(light * light, 10) - middle ** 2
    slope = (around(light * colours, 10) - middle * around(colours, 10)) / (varied + 0.12)
    large = around(slope, 10) * light + around(around(colours, 10) - slope * middle, 10)
    detail = colours - large
    large = (np.exp(large) - DARK).clip(0, 1) ** CONTRAST * BRIGHTER
    tint = ramp(large.max(-1, keepdims=True), 0.004, 0.02)
    large, detail = (grey(x) + tint * (x - grey(x)) for x in (large, detail))
    bright = large @ np.array([[0.2126], [0.7152], [0.0722]], np.float32)
    lift = LIFT * np.exp(-bright / (BRIGHTER * LIFTED))
    kept = 0.5 + 0.5 * bright / (bright + lift)
    result = np.log(large + lift * (large + 1e-4) / (bright + 1e-4) + DARK) + detail - grey(detail) * (1 - kept)
    # In dark things blue is the sky's mirror image. Rust and oil are brown.
    dull = 1 - ramp(np.exp(result).max(-1, keepdims=True), 0.03, 0.09)
    result[..., 2:] -= dull * (result[..., 2:] - result[..., :2].max(-1, keepdims=True)).clip(0)
    most = (np.exp(result) - DARK).max(-1, keepdims=True).clip(0.6)
    result += np.log((0.9 - 0.3 * np.exp((0.6 - most) / 0.3)) / most)
    return result, tint


# 3. The detail

def bands(x, number):
    """Detail of one, two, ... pixels, and what is left, half as large each time."""
    found = []
    for _ in range(number):
        small = resized(x, (x.shape[1] // 2, x.shape[0] // 2))
        found.append(x - resized(small, x.shape[1::-1]))
        x = small
    return found, x


def compare(photo, model):
    """How strong the model's detail is against the photo's, how surely both show the same, and how rough the photo is."""
    both, own, its = (around(x, 4).sum(-1, keepdims=True).clip(low) + 6e-4
                      for x, low in ((photo * model, None), (photo * photo, 0), (model * model, 0)))
    strength = np.sqrt((its - 4.5e-4) / (own - 4.5e-4))
    # Strong detail that looks a little different is print that the model could not read.
    strong = ramp(strength, 0.4, 0.75)
    same = ramp((both - 6e-4) / np.sqrt(own * its), 0.25 - 0.2 * strong, 0.6 - 0.3 * strong)
    return strength.clip(0, 2.2), same, np.sqrt((own - 6e-4) / 3)


def detailed(picture, colours, tint):
    """The colours in the photo's full size. Where the photo and the model show the same lines (print, rust), they are
    taken from the photo, as strong as the model has them. Where the model has none (the edge of a shadow), none."""
    half, full = colours.shape[1::-1], picture.shape[1::-1]
    sharp = LEVELS[picture]
    small = np.log(resized(np.exp(sharp), half))
    finest = sharp - resized(small, full)
    (fine, coarse), _ = bands(small, 2)
    (model_fine, model_coarse), rest = bands(colours, 2)
    fine, coarse, finest = (grey(x) + resized(tint, x.shape[1::-1]).clip(0, 1) * (x - grey(x)) for x in (fine, coarse, finest))

    strength_coarse, same_coarse, rough_coarse = compare(coarse, model_coarse)
    strength, same, rough = compare(fine, model_fine)
    # Print is garbled mostly in the finest detail. The coarser one knows better how much of it is real.
    strength = np.maximum(strength, (strength + resized(strength_coarse, half)) / 2)
    same = np.maximum(same, resized(same_coarse, half) * 0.9)
    # The edge of a shadow is as strong in coarse as in fine detail. Grain of leather, cloth and cast metal is
    # strongest in the finest, and stays, in grey.
    grain = 0.8 * ramp(rough / (resized(rough_coarse, half) + 0.01), 0.9, 1.5) * np.exp(-(rough / 0.3) ** 2)
    grain *= 1 - same * ramp(strength, 0.2, 0.5)

    x = resized(rest, coarse.shape[1::-1]) + same_coarse * strength_coarse * coarse + (1 - same_coarse) * model_coarse
    x = resized(x, half) + same * strength * fine + (1 - same) * model_fine + grain * grey(fine)
    finest = finest * resized(around(same * strength, 2), full).clip(0, 2) + grey(finest) * resized(around(grain, 2), full).clip(0, 1)
    return (np.exp(resized(x, full) + finest.clip(-1.2, 1.2)) - DARK).clip(0, 1)


def lamp_glass(colours, picture, kinds):
    """Gives lamp glass its colour, with the photo's own pattern in it, half as strong."""
    size = colours.shape[1::-1]
    light = grey(resized(LEVELS[picture], size))
    for number, (_, word, colour, _) in enumerate(MIRRORS, 1):
        here = resized((kinds == number).astype(np.float32), size)
        if word != "chrom" and here.max() > 0.5:
            pattern = (light - light[here > 0.5].mean()).clip(-1.2, 1.2) / 2
            colours = colours + here[..., None] * (np.log(np.array(colour, np.float32) + DARK) + pattern - colours)
    return colours


def chrome(light, picture, kinds, to_a_metre):
    """Clean chrome shows nothing but its surroundings: flat.py sees it black, or as bright as the mirror image.
    It becomes plain grey. Dust and rust on it stay."""
    size = kinds.shape[::-1]
    for number, (_, word, colour, wide) in enumerate(MIRRORS, 1):
        here = (kinds == number).astype(np.float32)
        if word != "chrom" or not here.any():
            continue
        bright = grey(around(resized(linear(picture / 255), size), 15))[..., 0]  # not where the photo shows a dark gap
        found = around(resized(light, size), 3).max(-1)
        here *= (1 - ramp(found, 0.05, 0.12) + ramp(found, 0.3, 0.45)) * ramp(bright, 0.05, 0.15)
        # Thinner strips are the gaps beside the part, not the part.
        across = round(wide * to_a_metre[number]) | 1
        here = cv2.morphologyEx(here, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (across, across)))
        here = cv2.GaussianBlur(here, (0, 0), 1.5)
        light = light + resized(here, light.shape[1::-1])[..., None] * (colour[0] - light)
    return light


def finish(wanted, missing):
    times = sorted(file.stem for file in (flat / "model").glob("*.jpg"))
    placed = [time_ for time_ in times if time_ in TIMES and not DOOR_OPEN[0] <= time_ <= DOOR_OPEN[1]]
    placed.sort(key=lambda t: (Photo(t).area == "Inside", t))  # so that the car changes rarely
    started, car = time.time(), Car()
    for time_, change in chain(agree(placed, car), ((time_, None) for time_ in times if time_ not in placed)):
        if wanted and time_ not in wanted or missing and (flat / f"{time_}.jpg").exists():
            continue
        photo, colours = opened(time_), read_model(time_)
        picture = np.asarray(photo.picture())
        if change is not None:
            colours = colours + resized(change, colours.shape[1::-1])
        colours, tint = curve(colours)
        kinds, to_a_metre = car.mirror(photo)
        light = chrome(detailed(picture, lamp_glass(colours, picture, kinds), tint), picture, kinds, to_a_metre)
        part = flat / f".{time_}.part"
        Image.fromarray((srgb(light) * 255 + 0.5).astype(np.uint8)).save(part, "JPEG", quality=92, subsampling=0)
        part.rename(flat / f"{time_}.jpg")
        print(time_, f"{time.time() - started:.0f} s", flush=True)


# Copies for Colab, and sheets to look at

def pack(folder, wanted):
    """The originals carry the place where they were taken. These copies are made from the pixels alone."""
    folder.mkdir(parents=True, exist_ok=True)
    number, part = 0, None
    for time_ in wanted or originals:
        if part is None or part.offset > 45e6:
            part = tarfile.open(folder / f"photos-{number:02d}.tar", "w")
            number += 1
        file = io.BytesIO()
        Image.fromarray(np.asarray(opened(time_).picture())).save(file, "JPEG", quality=92, subsampling=0)
        entry = tarfile.TarInfo(f"photos/{time_}.jpg")
        entry.size = file.tell()
        file.seek(0)
        part.addfile(entry, file)
        if part.offset > 45e6:
            part.close()
    part.close()


def labelled(picture, size, text):
    picture = picture.resize(size, Image.LANCZOS)
    ImageDraw.Draw(picture).text((6, 4), text, "yellow", ImageFont.load_default(18), stroke_width=2, stroke_fill="black")
    return picture


def stacked(rows, out):
    """Rows of pictures, one below the other."""
    sheet = Image.new("RGB", (max(sum(p.width + 4 for p in row) for row in rows), sum(max(p.height for p in row) + 4 for row in rows)))
    y = 0
    for row in rows:
        x = 0
        for picture in row:
            sheet.paste(picture, (x, y))
            x += picture.width + 4
        y += max(p.height for p in row) + 4
    sheet.save(out, quality=88)


def sheet(out, times, width=1000):
    """The photo on the left, its flat copy on the right; upright ones in pairs."""
    rows = []
    for time_ in sorted(times, key=lambda t: opened(t).height > opened(t).width):
        photo = opened(time_)
        size = (width, round(width * photo.height / photo.width)) if photo.width > photo.height else (width // 2, round(width / 2 * photo.height / photo.width))
        pair = [labelled(photo.picture(size[0] / photo.width), size, time_), labelled(Image.open(flat / f"{time_}.jpg"), size, "flat")]
        if rows and photo.height > photo.width and len(rows[-1]) == 2 and rows[-1][0].size == size:
            rows[-1] += pair
        else:
            rows.append(pair)
    stacked(rows, out)


def cut(out, name, most=40, columns=8, size=240):
    """One part cut out of the photos that show it largest: each photo above its flat copy."""
    car = Car()
    which = [number for number, part in enumerate(car.names) if part == name or part.startswith(name + "_")]
    found = []
    for file in sorted(file for file in flat.glob("*.jpg") if file.stem in TIMES):
        y, x = np.nonzero(np.isin(car.seen(Photo(file.stem))[0], which))
        if len(x) > 150:
            found.append((len(x), file.stem, x.min(), y.min(), x.max() + 1, y.max() + 1))
    rows = []
    found = sorted(sorted(found, reverse=True)[:most], key=lambda f: f[1])
    for start in range(0, len(found), columns):
        above, below = [], []
        for _, time_, *box in found[start:start + columns]:
            left, top, right, bottom = (edge * STEP for edge in box)
            half = max(right - left, bottom - top) * 0.53
            box = [(left + right) / 2 - half, (top + bottom) / 2 - half, (left + right) / 2 + half, (top + bottom) / 2 + half]
            above.append(labelled(Photo(time_).picture().crop([round(edge) for edge in box]), (size, size), time_))
            below.append(labelled(Image.open(flat / f"{time_}.jpg").crop([round(edge) for edge in box]), (size, size), ""))
        rows += [above, below]
    stacked(rows, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, first, rest in (("pack", "folder", "times"), ("finish", None, "times"), ("sheet", "out", "times"), ("part", "out", None)):
        command = commands.add_parser(name)
        if first:
            command.add_argument(first, type=Path)
        if rest:
            command.add_argument(rest, nargs="*")
        if name == "part":
            command.add_argument("name")
        if name == "finish":
            command.add_argument("--missing", action="store_true", help="only photos that are not there yet")
    given = parser.parse_args()
    if given.command == "pack":
        pack(given.folder, given.times)
    elif given.command == "finish":
        finish(given.times, given.missing)
    elif given.command == "sheet":
        sheet(given.out, given.times)
    else:
        cut(given.out, given.name)


if __name__ == "__main__":
    main()
