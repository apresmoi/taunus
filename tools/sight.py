"""Find out from where each part of the shut car can be seen.

Usage: python tools/sight.py        for the car that CAR names. tools/models.py runs it at the end

Most parts are hidden most of the time, and the website need not draw those. From many directions all around, rays fall
on the car close beside each other, for each direction from a few places near it. Whatever part they meet can be seen
from there. Glass lets them through. Writes sight.json beside the car's models.json: how many directions, as in evenly()
of web/src/viewer/look/lamps.ts, and for each part the numbers of those from which it is seen, as bits of a number in base
16. Parts that are seen from everywhere are left out.

What somebody sees who stands beside the car comes first when the website loads it: web/pack.mjs packs that apart, and is
told how much of the picture each part takes.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import trimesh

from model_meshes import meshes_of
from places import HERE, MODELS, PRIVATE, PUBLISHED, ROOT

WAYS = 128
CLOSE = 0.0055  # metres between the rays
# Where to look from around each direction: so many degrees beside it, turned around it by so many, from so many metres
PLACES = [(0, 0, 60), (8, 20, 4), (8, 110, 7), (8, 200, 4), (8, 290, 7)]
CLEAR = re.compile(r"glass|clear")  # materials that one sees through, unless it is a mirror's
BESIDE = -0.05, 0.75  # heights of the directions from which somebody looks who stands beside the car


def ways():
    i = np.arange(WAYS)
    y = 1 - (2 * i + 1) / WAYS
    across, turn = np.sqrt(1 - y * y), i * np.pi * (3 - np.sqrt(5))
    return np.stack([np.cos(turn) * across, y, np.sin(turn) * across], 1)


def parts_of(folder):
    """The triangles of all parts that a list names, each with "group:node" of its part and the versions that have it."""
    listed = json.loads((folder / "models.json").read_text())
    kept = {(part["group"], part["node"]): part for part in listed["parts"] if not part.get("standIn")}
    base = listed.get("base")
    sources = [meshes_of(MODELS, set(kept), folder.parent == PRIVATE)]
    if base:
        fits, no = [[re.compile(pattern) for pattern in base[key]] for key in ("fits", "not")]
        other = ROOT / "cars" / base["car"] / "models"
        lent = {}
        for part in json.loads((ROOT / "web/public/cars" / base["car"] / "models/models.json").read_text())["parts"]:
            name = f"{part['group']}/{part['node']}"
            if (part["group"], part["node"]) not in kept and not part.get("standIn") and any(p.search(name) for p in fits) and not any(p.search(name) for p in no):
                lent[part["group"], part["node"]] = {"versions": base["versions"].get(name)}
        sources.append(meshes_of(other, set(lent)))
        kept |= lent
    for source in sources:
        for (group, part), mesh, place in source:
            if CLEAR.search(mesh.visual.material.name) and "mirror" not in mesh.visual.material.name:
                yield f"{group}:{part}", None, None, None
            else:
                yield f"{group}:{part}", kept[group, part].get("versions"), trimesh.transform_points(mesh.vertices, place), mesh.faces


def seen_from(car, owner, many, middle, way):
    """How many rays each part stops at most of those from around a direction."""
    found = np.zeros(many, int)
    side = np.cross([0, 1, 0] if abs(way[1]) < 0.9 else [0, 0, 1], way)
    side /= np.linalg.norm(side)
    above = np.cross(way, side)
    for beside, turn, far in PLACES:
        lean, turn = np.radians(beside), np.radians(turn)
        towards = way * np.cos(lean) + (side * np.cos(turn) + above * np.sin(turn)) * np.sin(lean)
        across = np.cross(above, towards)
        across /= np.linalg.norm(across)
        up = np.cross(towards, across)
        flat = np.stack([(car.vertices - middle) @ across, (car.vertices - middle) @ up], 1)
        u, v = np.meshgrid(*[np.arange(low, high, CLOSE) for low, high in zip(flat.min(0), flat.max(0))])
        eye = middle + towards * far
        rays = middle + u.reshape(-1, 1) * across + v.reshape(-1, 1) * up - eye
        rays /= np.linalg.norm(rays, axis=1, keepdims=True)
        hit = car.ray.intersects_first(np.broadcast_to(eye, rays.shape).copy(), rays)
        found = np.maximum(found, np.bincount(owner[hit[hit >= 0]], minlength=many))
    return found


def main(folder):
    """Writes sight.json. Returns how many rays from beside the car end at each part."""
    pieces = list(parts_of(folder))
    clear = {name for name, _, places, _ in pieces if places is None}
    names = sorted({name for name, _, places, _ in pieces if places is not None})
    number = {name: i for i, name in enumerate(names)}
    versions = sorted({version for _, only, _, _ in pieces for version in only or ()}) or [None]
    seen = np.zeros((len(names), WAYS), int)
    for version in versions:  # what one of them has could hide what is open to view on another
        points, faces, owner, count = [], [], [], 0
        for name, only, places, triangles in pieces:
            if places is None or (only and version not in only):
                continue
            points.append(places)
            faces.append(triangles + count)
            owner.append(np.full(len(triangles), number[name]))
            count += len(places)
        car = trimesh.Trimesh(np.vstack(points), np.vstack(faces), process=False)
        owner = np.concatenate(owner)
        car.ray.intersects_first(np.array([[0.0, 9, 0]]), np.array([[0.0, -1, 0]]))  # makes it ready
        with ThreadPoolExecutor(6) as workers:
            for i, found in enumerate(workers.map(lambda way: seen_from(car, owner, len(names), car.bounds.mean(0), way), ways())):
                seen[:, i] = np.maximum(seen[:, i], found)
    bits = {name: sum(1 << int(i) for i in np.flatnonzero(row)) for name, row in zip(names, seen)}
    known = {name: f"{value:x}" for name, value in bits.items() if name not in clear and value.bit_count() < WAYS}
    text = json.dumps({"ways": WAYS, "parts": known})
    (folder / "sight.json").write_text(text)
    print(f"{HERE.name}: {len(known)} of {len(bits)} parts are hidden from somewhere, {sum(value == '0' for value in known.values())} from everywhere")
    height = ways()[:, 1]
    beside = seen[:, (height > BESIDE[0]) & (height < BESIDE[1])].sum(1)
    return {name: int(rays) for name, rays in zip(names, beside)}


if __name__ == "__main__":
    main(PUBLISHED / "models")
    if (PRIVATE / "models/models.json").exists():
        main(PRIVATE / "models")
