"""Find out from where each part of the shut car can be seen.

Usage: python tools/sight.py        for the car that CAR names. tools/models.py runs it at the end

Most parts are hidden most of the time, and the website need not draw those. From many directions all around, rays fall
on the car close beside each other, for each direction from a few places near it. Whatever part they meet can be seen
from there. Glass lets them through. Writes sight.json beside the car's models.json: how many directions, as in evenly()
of web/src/viewer/look/lamps.ts, and for each part the numbers of those from which it is seen, as bits of a number in base
16. Parts that are seen from everywhere are left out.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import trimesh

from places import HERE, MODELS, PRIVATE, PUBLISHED, ROOT

WAYS = 128
CLOSE = 0.0055  # metres between the rays
# Where to look from around each direction: so many degrees beside it, turned around it by so many, from so many metres
PLACES = [(0, 0, 60), (8, 20, 4), (8, 110, 7), (8, 200, 4), (8, 290, 7)]
CLEAR = re.compile(r"glass|clear")  # materials that one sees through, unless it is a mirror's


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
    sources = [(group["id"], next((MODELS / group["id"]).glob("*.glb"))) for group in listed["groups"]]
    if base:
        fits, no = [[re.compile(pattern) for pattern in base[key]] for key in ("fits", "not")]
        other = ROOT / "cars" / base["car"] / "models"
        own = {group["id"] for group in listed["groups"]}
        for part in json.loads((ROOT / "web/public/cars" / base["car"] / "models/models.json").read_text())["parts"]:
            name = f"{part['group']}/{part['node']}"
            if part["group"] not in own and not part.get("standIn") and any(p.search(name) for p in fits) and not any(p.search(name) for p in no):
                kept[part["group"], part["node"]] = part
        sources += [(group, next((other / group).glob("*.glb"))) for group in sorted({group for group, _ in kept} - own)]
    for group, file in sources:
        scene = trimesh.load_scene(file, process=False)
        parents = scene.graph.transforms.parents
        for node in scene.graph.nodes_geometry:
            part = node
            while part is not None and (group, part) not in kept:
                part = parents.get(part)
            if part is None:
                continue
            place, name = scene.graph[node]
            mesh = scene.geometry[name]
            if CLEAR.search(mesh.visual.material.name) and "mirror" not in mesh.visual.material.name:
                yield f"{group}:{part}", None, None, None
            else:
                yield f"{group}:{part}", kept[group, part].get("versions"), trimesh.transform_points(mesh.vertices, place), mesh.faces


def seen_from(car, owner, many, middle, way):
    """Which parts are seen from around a direction."""
    found = np.zeros(many, bool)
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
        found[np.unique(owner[hit[hit >= 0]])] = True
    return found


def main():
    folder = PUBLISHED / "models"
    pieces = list(parts_of(folder))
    clear = {name for name, _, places, _ in pieces if places is None}
    names = sorted({name for name, _, places, _ in pieces if places is not None})
    number = {name: i for i, name in enumerate(names)}
    versions = sorted({version for _, only, _, _ in pieces for version in only or ()}) or [None]
    seen = np.zeros((len(names), WAYS), bool)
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
                seen[found, i] = True
    bits = {name: sum(1 << int(i) for i in np.flatnonzero(row)) for name, row in zip(names, seen)}
    known = {name: f"{value:x}" for name, value in bits.items() if name not in clear and value.bit_count() < WAYS}
    text = json.dumps({"ways": WAYS, "parts": known})
    (folder / "sight.json").write_text(text)
    if PRIVATE.joinpath("models").exists():
        (PRIVATE / "models/sight.json").write_text(text)
    print(f"{HERE.name}: {len(known)} of {len(bits)} parts are hidden from somewhere, {sum(value == '0' for value in known.values())} from everywhere")


if __name__ == "__main__":
    main()
