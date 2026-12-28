"""Checks inside.glb: its description, and which parts run through parts of the other groups or through each other.

Usage: ../../../../tools/heavy ~/.venvs/taunus-accessories/bin/python check.py [--apart]

Every edge of a part is followed as a short ray. Where it meets a triangle of another part, the two surfaces cross. The list says how
many edges do and between which corners of the car (millimetres), so that a glance tells a screw in its hole from a real clash.
--apart moves the group's parts out step by step instead and lists what bumps into what on the way.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
GROUPS = {"body": "taunus-coupe.glb", "systems": "systems.glb", "front": "front.glb", "drivetrain": "drivetrain.glb", "accessories": "accessories.glb", "engine": "engine.glb", "structure": "structure.glb", "wiring": "wiring.glb"}
FIELDS = {"name", "es", "id", "catalogue", "material", "exact", "source", "explode", "step"}
MAY = {"moves"}
KINDS = {"manual", "catalogue", "scan", "drawing", "estimated"}
# What belongs together: a part may cross those listed with it
TOGETHER = [("dash", "glovebox", "vent", "crash", "ashtray", "brake-warning", "bonnet", "switch", "cigar", "radio"), ("instrument", "gauge", "speedometer", "tachometer", "-lamp"), ("column", "ignition", "stalk"), ("ac-",),
            ("console", "gear-lever-boot", "oil-pressure-gauge", "voltmeter", "ac-control"), ("door-", "window-"), ("front-", ), ("rear-s",), ("seat-belt", "rear-side"), ("mirror",), ("boot",)]


def load(path, prefix=""):
    """Every node as (points, triangles), metres."""
    scene, out = trimesh.load(path, process=False), {}
    for node in scene.graph.nodes_geometry:
        place, geometry = scene.graph[node]
        mesh = scene.geometry[geometry]
        # A part of several materials comes as several nodes, such as voltmeter_1 and voltmeter_2.
        name = prefix + re.sub(r"_\d+$", "", node)
        points, faces = out.get(name, (np.zeros((0, 3)), np.zeros((0, 3), int)))
        out[name] = (np.vstack([points, trimesh.transform_points(mesh.vertices, place)]), np.vstack([faces, np.asarray(mesh.faces) + len(points)]))
    return out


def edges(points, faces):
    _, index = np.unique(np.round(points * 1e5).astype(np.int64), axis=0, return_inverse=True)
    index = index.reshape(-1)
    pairs = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, first = np.unique(np.sort(index[pairs], 1), axis=0, return_index=True)
    return points[pairs[first, 0]], points[pairs[first, 1]]


def crossings(one, other):
    """Places where edges of one part go through the surface of the other."""
    (p, f), (q, g) = one, other
    low, high = np.maximum(p.min(0), q.min(0)) - 1e-4, np.minimum(p.max(0), q.max(0)) + 1e-4
    if (low > high).any():
        return np.zeros((0, 3))
    a, b = edges(p, f)
    near = np.all((np.maximum(a, b) > low) & (np.minimum(a, b) < high), 1)
    a, b = a[near], b[near]
    if not len(a):
        return np.zeros((0, 3))
    way = b - a
    long = np.linalg.norm(way, axis=1)
    keep = long > 1e-6
    a, way, long = a[keep], way[keep] / long[keep, None], long[keep]
    mesh = trimesh.Trimesh(q, g, process=False)
    place, ray, _ = RayMeshIntersector(mesh).intersects_location(a, way, multiple_hits=False)
    if not len(place):
        return place
    d = np.linalg.norm(place - a[ray], axis=1)
    return place[(d < long[ray] - 2e-4) & (d > 2e-4)]


def related(a, b):
    return any(any(w in a for w in words) and any(w in b for w in words) for words in TOGETHER)


def report(pairs, least=3):
    for (a, b), spots in sorted(pairs.items(), key=lambda kv: -len(kv[1])):
        if len(spots) >= least:
            lo, hi = (spots.min(0) * 1000).round().astype(int), (spots.max(0) * 1000).round().astype(int)
            print(f"  {a:32} {b:38} {len(spots):5}   x {lo[0]:5}..{hi[0]:<5} y {lo[1]:5}..{hi[1]:<5} z {lo[2]:5}..{hi[2]:<5}")


def main():
    mine = load(HERE / "inside.glb")
    about = json.loads((HERE / "inside.json").read_text())["parts"]
    total = sum(len(f) for _, f in mine.values())
    assert set(mine) == set(about), set(mine) ^ set(about)
    assert all(set(v) - MAY == FIELDS and v["exact"] in KINDS for v in about.values())
    assert total < 420_000, total
    kinds = {k: sum(v["exact"] == k for v in about.values()) for k in sorted(KINDS)}
    print(f"{len(mine)} nodes, {total} triangles, sizes from {kinds}")
    if "--apart" in sys.argv:
        return apart(mine, about)
    others = {}
    for group, name in GROUPS.items():
        path = HERE.parent / group / name
        if path.exists():
            others |= load(path, group + "/")
    found = {}
    for a, one in mine.items():
        for b, other in others.items():
            spots = np.vstack([crossings(one, other), crossings(other, one)])
            if len(spots):
                found[a, b] = spots
    print("through other groups:")
    report(found)
    found, names = {}, list(mine)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not related(a, b):
                spots = np.vstack([crossings(mine[a], mine[b]), crossings(mine[b], mine[a])])
                if len(spots):
                    found[a, b] = spots
    print("through each other:")
    report(found)


def apart(mine, about):
    """Follows the parts as the website moves them, and reports new crossings on the way."""
    steps = max(v["step"] for v in about.values())
    overlap = 3
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    names, found = list(mine), {}
    start = {(a, b) for i, a in enumerate(names) for b in names[i + 1:] if len(crossings(mine[a], mine[b])) or len(crossings(mine[b], mine[a]))}
    for amount in np.linspace(0, 1, 13)[1:]:
        taken = amount * (steps + overlap - 1)
        now = {n: (p + np.array(about[n]["explode"]) * ease((taken - about[n]["step"] + 1) / overlap), f) for n, (p, f) in mine.items()}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if (a, b) in start:
                    continue
                spots = np.vstack([crossings(now[a], now[b]), crossings(now[b], now[a])])
                if len(spots) > len(found.get((a, b), ((), 0))[0]):
                    found[a, b] = (spots, amount)
    print("met on the way out (most edges at once, and how far apart the car was then):")
    for (a, b), (spots, amount) in sorted(found.items(), key=lambda kv: -len(kv[1][0])):
        if len(spots) >= 4:
            print(f"  {a:32} {b:34} {len(spots):5}   at {amount:.2f}")


if __name__ == "__main__":
    main()
