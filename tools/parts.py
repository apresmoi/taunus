"""Split the engine model into named parts.

Every part is outlined in each photo that shows it, by Apple's Core ML version of the SAM 2.1
segmentation model. The photos then vote on which triangles of the model belong to it.

Usage: python parts.py <model.glb> <cameras.json> <photos-folder> <sam-models-folder> <output-folder>

parts.json, next to this script, names the parts. For each: "area" is the box it lies in, seen from
above (x from, x to, z from, z to), and "points" are spots on it, as x, z on the uppermost surface or
as x, y, z. A part with "hue" is picked by colour instead (degrees), for wires too thin to outline.

<photos-folder> holds lens-corrected photos turned upright. <sam-models-folder> holds the three
packages from https://huggingface.co/apple/coreml-sam2.1-large.

Writes parts.json (name, place and size of each part) and parts.bin (the part of every triangle, one
byte each in the order of the model file, 255 for none).
"""
import json
import sys
from pathlib import Path

import coremltools as ct
import numpy as np
import trimesh
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation

VIEW_WIDTH = 800  # pixels across at which triangles are looked up in each photo
SAM_SIZE = 1024
UPRIGHT = {3: 180, 6: 90, 8: -90}  # EXIF orientation: how far the camera turns to match the upright photo
SAME_SPOT = 0.02  # a point counts as visible if the surface seen in its place is this close


class Sam:
    """Outlines an object in a picture from points on it, points off it, and a box around it."""

    def __init__(self, folder):
        self.encoder, self.prompter, self.decoder = [
            ct.models.MLModel(str(next(Path(folder).glob(f"*{part}*.mlpackage"))), compute_units=ct.ComputeUnit.CPU_AND_GPU)
            for part in ("ImageEncoder", "PromptEncoder", "MaskDecoder")
        ]

    def outline(self, picture, on, off, box):
        """Three candidate masks, 256 x 256, positive inside, with a confidence each. Places are 0 to 1."""
        seen = self.encoder.predict({"image": picture.resize((SAM_SIZE, SAM_SIZE), Image.LANCZOS)})
        places = np.array([*box, *on, *off], np.float32) * SAM_SIZE
        kinds = np.array([2, 3] + [1] * len(on) + [0] * len(off), np.int32)
        prompt = self.prompter.predict({"points": places[None], "labels": kinds[None]})
        result = self.decoder.predict({
            "image_embedding": seen["image_embedding"], "feats_s0": seen["feats_s0"], "feats_s1": seen["feats_s1"],
            "sparse_embedding": prompt["sparse_embeddings"], "dense_embedding": prompt["dense_embeddings"],
        })
        return result["low_res_masks"][0], result["scores"][0]


class View:
    """A photo, and which triangle of the model each of its pixels shows."""

    def __init__(self, camera, photo, mesh):
        self.path = photo
        turn = UPRIGHT.get(camera["exifOrientation"], 0)
        width, height = camera["width"], camera["height"]
        if abs(turn) == 90:
            width, height = height, width
        scale = VIEW_WIDTH / max(width, height)
        self.width, self.height = round(width * scale), round(height * scale)
        self.focal = camera["focalPx"] * scale
        self.position = np.array(camera["position"])
        self.rotation = (Rotation.from_quat(camera["quaternion"]) * Rotation.from_euler("z", turn, degrees=True)).as_matrix()

        x, y = np.meshgrid(np.arange(self.width) + 0.5, np.arange(self.height) + 0.5)
        rays = np.stack([x - self.width / 2, self.height / 2 - y, np.full(x.shape, -self.focal)], -1).reshape(-1, 3) @ self.rotation.T
        self.triangles = mesh.ray.intersects_first(np.broadcast_to(self.position, rays.shape), rays).reshape(self.height, self.width)

    def project(self, points):
        """Pixel positions, and how far in front of the camera the points are."""
        local = (np.atleast_2d(points) - self.position) @ self.rotation
        depth = -local[:, 2]
        safe = np.where(depth > 1e-6, depth, 1e-6)
        return np.stack([self.width / 2 + self.focal * local[:, 0] / safe, self.height / 2 - self.focal * local[:, 1] / safe], 1), depth

    def shows(self, points, centres):
        """The pixels of those points that are not hidden behind something else."""
        pixels, depth = self.project(points)
        result = []
        for (x, y), z, point in zip(pixels, depth, points):
            if z > 0.05 and 3 <= x < self.width - 3 and 3 <= y < self.height - 3:
                near = self.triangles[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2]
                near = near[near >= 0]
                if len(near) and np.linalg.norm(centres[near] - point, axis=1).min() < SAME_SPOT:
                    result.append((x, y))
        return np.array(result).reshape(-1, 2)


def vote(name, others, points, area, view, sam, centres, votes, weights):
    """Outlines one part in one photo and adds what it says about each triangle."""
    on = view.shows(points, centres)
    shown = view.triangles[view.triangles >= 0]
    if not len(on) or np.isin(shown, area).sum() < 40:
        return False
    rows, columns = np.nonzero(np.isin(view.triangles, area) & (view.triangles >= 0))
    low = np.percentile(np.stack([columns, rows], 1), 2, axis=0)
    high = np.percentile(np.stack([columns, rows], 1), 98, axis=0) + 1
    # Outline it in a crop, where it is larger than in the whole photo.
    margin = 0.18 * (high - low).max() + 8
    left, top = np.floor(np.maximum(low - margin, 0)).astype(int)
    right, bottom = np.ceil(np.minimum(high + margin, [view.width, view.height])).astype(int)
    size = np.array([right - left, bottom - top])
    if size.min() < 25:
        return False
    photo = Image.open(view.path).convert("RGB")
    scale = photo.width / view.width
    crop = photo.crop([round(v * scale) for v in (left, top, right, bottom)])

    place = lambda pixels: (pixels - [left, top]) / size
    inside = lambda places: places[((places > 0.02) & (places < 0.98)).all(1)] if len(places) else places
    off = [p for other in others for p in inside(place(view.shows(other, centres)))[:2]]
    off = sorted(off, key=lambda p: np.linalg.norm(place(on) - p, axis=1).min())[:5]
    masks, scores = sam.outline(crop, list(place(on)[:6]), off, np.clip([place(low), place(high)], 0, 1))

    covers = lambda mask, places: np.mean([mask[min(int(y * 256), 255), min(int(x * 256), 255)] > 0 for x, y in places]) if len(places) else 0
    best = max(range(3), key=lambda i: scores[i] + 0.8 * covers(masks[i], place(on)) - 0.25 * covers(masks[i], off))
    mask = Image.fromarray(np.clip(masks[best].astype(np.float32), -12, 12)).resize(tuple(int(v) for v in size), Image.BILINEAR)
    chance = 1 / (1 + np.exp(-np.asarray(mask)))
    hit = view.triangles[top:bottom, left:right]
    known = hit >= 0
    trust = max(float(scores[best]), 0.05)
    np.add.at(votes, hit[known], trust * chance[known])
    np.add.at(weights, hit[known], trust)
    return True


def colour_of_triangles(views, count):
    total, seen = np.zeros((count, 3)), np.zeros(count)
    for view in views:
        photo = np.asarray(Image.open(view.path).convert("RGB").resize((view.width, view.height), Image.LANCZOS), float)
        known = view.triangles >= 0
        np.add.at(total, view.triangles[known], photo[known])
        np.add.at(seen, view.triangles[known], 1)
    return total / np.maximum(seen, 1)[:, None]


def has_hue(colours, low, high):
    top, bottom = colours.max(1), colours.min(1)
    red, green, blue = colours.T
    hue = np.degrees(np.arctan2(np.sqrt(3) * (green - blue), 2 * red - green - blue)) % 360
    return (hue > low) & (hue < high) & (top - bottom > 0.52 * top) & (top > 110)


def main(model, cameras, photos, sam_folder, output):
    mesh = trimesh.load(model, force="mesh", process=False)
    centres, areas, count = mesh.triangles_center, mesh.area_faces, len(mesh.faces)
    parts = json.loads(Path(__file__).with_name("parts.json").read_text())
    names = sorted(parts, key=str.lower)
    views = [View(camera, Path(photos) / camera["file"], mesh) for camera in json.loads(Path(cameras).read_text())]
    print(f"{len(views)} photos, {count} triangles")

    def spot(place):
        if len(place) == 3:
            return centres[np.linalg.norm(centres - place, axis=1).argmin()]
        near = np.linalg.norm(centres[:, [0, 2]] - place, axis=1) < 0.008
        return centres[near][centres[near][:, 1].argmax()]

    points = {name: np.array([spot(place) for place in parts[name].get("points", [])]).reshape(-1, 3) for name in names}

    def in_area(name, margin=0.0):
        x0, x1, z0, z1 = parts[name]["area"]
        x, z = centres[:, 0], centres[:, 2]
        return (x > x0 - margin) & (x < x1 + margin) & (z > z0 - margin) & (z < z1 + margin)

    sam, chance = Sam(sam_folder), np.zeros((len(names), count), np.float32)
    colours = colour_of_triangles(views, count)
    for i, name in enumerate(names):
        if "hue" in parts[name]:
            chance[i] = in_area(name) & has_hue(colours, *parts[name]["hue"])
            continue
        votes, weights = np.zeros(count), np.zeros(count)
        floor = points[name][:, 1].min() - 0.12  # what lies far below the part is not worth framing
        area = np.flatnonzero(in_area(name) & (centres[:, 1] > floor))
        others = [points[other] for other in names if other != name]
        used = sum(vote(name, others, points[name], area, view, sam, centres, votes, weights) for view in views)
        chance[i] = np.where(weights > 0, votes / np.maximum(weights, 1e-6), 0) * in_area(name, 0.02)
        print(f"{name}: outlined in {used} photos", flush=True)

    # Smooth the votes over neighbouring triangles, then give each triangle its likeliest part.
    pairs = mesh.face_adjacency
    links = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(count, count)).tocsr()
    links = links + links.T
    neighbours = np.maximum(np.asarray(links.sum(1)).ravel(), 1)
    for _ in range(4):
        chance = 0.5 * chance + 0.5 * (links @ chance.T / neighbours[:, None]).T
    part_of = np.where(chance.max(0) > 0.5, chance.argmax(0), -1)

    def islands(mask):
        """Splits some of the triangles into connected groups."""
        members = np.flatnonzero(mask)
        place = np.full(count, -1)
        place[members] = np.arange(len(members))
        inner = pairs[mask[pairs[:, 0]] & mask[pairs[:, 1]]]
        graph = coo_matrix((np.ones(len(inner)), (place[inner[:, 0]], place[inner[:, 1]])), shape=(len(members),) * 2)
        return members, connected_components(graph, directed=False)[1]

    for i, name in enumerate(names):  # drop small islands away from the part's own points
        members, group = islands(part_of == i)
        if not len(members):
            sys.exit(f"{name} was not found in the model")
        size = np.bincount(group, areas[members])
        keep = size > (0.00025 if "hue" in parts[name] else 0.06 * size.sum())
        for point in points[name]:
            keep[group[np.linalg.norm(centres[members] - point, axis=1).argmin()]] = True
        part_of[members[~keep[group]]] = -1
    members, group = islands(part_of < 0)
    size = np.bincount(group, areas[members])
    for hole in np.flatnonzero(size < 0.0025):  # close small holes that lie inside one part
        triangles = members[group == hole]
        around = part_of[links[triangles].indices]
        around = around[around >= 0]
        if len(around) and np.bincount(around).max() > 0.8 * len(around):
            part_of[triangles] = np.bincount(around).argmax()

    listed = []
    for i, name in enumerate(names):
        members = np.flatnonzero(part_of == i)
        centre = np.average(centres[members], axis=0, weights=areas[members])
        distance = np.linalg.norm(centres[members] - centre, axis=1)
        label = centres[members][np.linalg.norm(centres[members] - centre - [0, 0.1, 0], axis=1).argmin()]
        listed.append({"name": name, "center": centre.round(4).tolist(), "radius": round(float(np.percentile(distance, 97)), 4),
                       "label": label.round(4).tolist()})
    Path(output, "parts.json").write_text(json.dumps(listed, indent=1))
    part_of.astype(np.uint8).tofile(Path(output, "parts.bin"))  # -1 becomes 255
    print(f"{len(names)} parts cover {100 * areas[part_of >= 0].sum() / areas.sum():.0f}% of the surface")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])
