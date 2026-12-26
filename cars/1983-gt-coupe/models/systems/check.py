"""Looks for parts of this group that go through each other or through parts of the other groups.

Usage: tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/systems/check.py [group ...] [--all]
       tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/systems/check.py --scan

A pair is listed when edges of one part cross the other's surface. "deep" is how far points of our part lie inside the
other one (only for closed parts); "edges" counts the crossing edges. Without --all, pairs that belong together (a hose on
its stub, a bolt in its flange, listed in TOUCH) and depths under 3 mm are left out.

--scan measures instead how far the scan's own surface of a part (in the website's scan/parts.json) lies from the model of it.
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools"))
from places import PUBLISHED

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

MODELS = Path(__file__).resolve().parent.parent
FILES = {"engine": "engine/engine.glb", "accessories": "accessories/accessories.glb", "drivetrain": "drivetrain/drivetrain.glb", "front": "front/front.glb", "body": "body/taunus-coupe.glb",
         "structure": "structure/structure.glb", "inside": "inside/inside.glb", "wiring": "wiring/wiring.glb"}
# Pairs that are meant to touch or to sit in each other: (our part, the other part), as patterns.
TOUCH = [
    ("exhaust-", "exhaust-"), ("exhaust-front", "gearbox"), ("exhaust-front-flange", "headers"), ("fuel-tank-strap", "fuel-tank"), ("fuel-", "fuel-"), ("brake-", "brake-"), ("pedal|brake-light|accel", "pedal|accel|brake-servo"),
    ("radiator", "radiator|shroud|thermostat|overflow"), ("fan", "fan|pulley|water-pump"), ("thermostat", "thermostat|head|hose"), ("overflow", "overflow|radiator"), ("heater|choke", "heater|choke|thermostat"),
    ("wiper", "wiper"), ("washer", "washer"), ("hose", "water-pump|automatic-choke|intake-manifold|fuel-pump|fuel-hose"), ("accelerator-cable", "throttle"), ("brake-hose|brake-pipe-axle", "back-plate|rear-axle"),
    ("wiper-(pivot|motor)|washer-(jet|hose|tank)", "cowl|engine-bay-edges|inner-wing|bulkhead|water-channel"), ("heater-case|(brake-servo|pedal)-bracket|accelerator-(lever|cable)|brake-servo-pushrod", "bulkhead|engine-bay-edges"),
    ("exhaust-(middle|rear)-hanger|fuel-supply-line", "floor|rail|carpet"), ("brake-pipe-front-right", "inner-wing-right"), ("brake-pipe-rear|brake-hose-rear", "rail"), ("accelerator-cable", "throttle-cable"), ("heater-control", "dashboard|control|bezel|panel"), ("pedal-pad|accelerator-pedal", "carpet"), ("exhaust-rear-silencer", "exhaust-tip"), ("fuel-cap|fuel-filler", "fender|flap"),
]


def load(path):
    scene = trimesh.load(path, process=False)
    for name in sorted(scene.graph.nodes_geometry):
        place, key = scene.graph[name]
        m = scene.geometry[key]
        yield name, trimesh.Trimesh(trimesh.transform_points(m.vertices, place) * 1000, m.faces, process=False)


def crossing(a, b):
    """Middles of a's edges that pass through b's surface, in millimetres."""
    edges = np.unique(np.sort(np.vstack([a.faces[:, [0, 1]], a.faces[:, [1, 2]], a.faces[:, [2, 0]]]), axis=1), axis=0)
    p, q = a.vertices[edges[:, 0]], a.vertices[edges[:, 1]]
    low, high = b.bounds
    near = ((np.minimum(p, q) < high) & (np.maximum(p, q) > low)).all(1)
    p, q = p[near], q[near]
    long = np.linalg.norm(q - p, axis=1)
    keep = long > .01
    p, q, long = p[keep], q[keep], long[keep]
    if not len(p):
        return np.zeros((0, 3))
    ray = RayMeshIntersector(b)
    spots, which, _ = ray.intersects_location(p, (q - p) / long[:, None], multiple_hits=False)
    inside = np.linalg.norm(spots - p[which], axis=1) < long[which]
    return spots[inside]


def depth(a, b, count=1500):
    """How far points on a's surface lie inside b, when b is closed: decided by three rays."""
    points, _ = trimesh.sample.sample_surface(a, count, seed=1)
    points = np.vstack([points, a.vertices[:4000]])
    low, high = b.bounds
    points = points[((points > low) & (points < high)).all(1)]
    if not len(points):
        return 0.0, None
    ray, votes = RayMeshIntersector(b), np.zeros(len(points), int)
    for way in ((.03, 1, .05), (1, .04, .02), (.05, .03, -1)):
        way = np.tile(np.array(way) / np.linalg.norm(way), (len(points), 1))
        _, which, _ = ray.intersects_location(points, way, multiple_hits=True)
        votes += np.bincount(which, minlength=len(points)) % 2
    points = points[votes == 3]
    if not len(points):
        return 0.0, None
    _, away, _ = trimesh.proximity.closest_point(b, points[:: max(1, len(points) // 400)])
    chosen = points[:: max(1, len(points) // 400)]
    return float(away.max()), chosen[away.argmax()]


SCANNED = {"Brake booster": "brake-servo", "Brake fluid reservoir": "brake-reservoir", "Coolant overflow tank": "overflow-tank", "Fan shroud": "fan-shroud", "Fuel filter": "fuel-filter", "Heater box": "heater-(case|blower-plate|core)",
           "Radiator": "radiator", "Upper radiator hose": "radiator-hose", "Washer tank": "washer-tank"}


def against_scan(ours):
    import json
    sys.path.insert(0, str(MODELS))
    import frame
    scans = PUBLISHED / "private/scan"
    scan = trimesh.load(scans / "engine-bay.glb", force="mesh", process=False)
    label = np.fromfile(scans / "parts.bin", np.uint8)
    corners = frame.scan_to_car(scan.vertices) * 1000
    for i, part in enumerate(json.loads((scans / "parts.json").read_text())):
        if part["name"] not in SCANNED:
            continue
        points, _ = trimesh.sample.sample_surface(trimesh.Trimesh(corners, scan.faces[label == i], process=False), 3000, seed=1)
        model = [m for name, m in ours if re.match(SCANNED[part["name"]], name)]
        model = trimesh.Trimesh(np.vstack([m.vertices for m in model]), np.vstack([m.faces + s for m, s in zip(model, np.cumsum([0] + [len(m.vertices) for m in model[:-1]]))]), process=False)
        _, away, _ = trimesh.proximity.closest_point(model, points)
        print(f"{part['name']:24} half of the scan's surface within {np.median(away):4.1f} mm of the model, 80 % within {np.percentile(away, 80):4.1f} mm")


def meant(one, other):
    return any((re.search(x, one) and re.search(y, other)) or (re.search(x, other) and re.search(y, one)) for x, y in TOUCH)


if __name__ == "__main__":
    everything = "--all" in sys.argv
    groups = [g for g in sys.argv[1:] if not g.startswith("--")] or ["systems", *FILES]
    ours = list(load(MODELS / "systems/systems.glb"))
    if "--scan" in sys.argv:
        against_scan(ours)
        sys.exit()
    found = 0
    for group in groups:
        path = MODELS / ("systems/systems.glb" if group == "systems" else FILES[group])
        if not path.exists():
            print(f"{group}: not there yet")
            continue
        theirs = ours if group == "systems" else list(load(path))
        for i, (name, a) in enumerate(ours):
            for j, (other, b) in enumerate(theirs):
                if (group == "systems" and j <= i) or not ((a.bounds[0] < b.bounds[1]) & (b.bounds[0] < a.bounds[1])).all():
                    continue
                if not everything and meant(name, other):
                    continue
                spots = np.vstack([crossing(a, b), crossing(b, a)])
                if not len(spots):
                    continue
                deep, where = depth(a, b)
                back, there = depth(b, a)
                if back > deep:
                    deep, where = back, there
                if deep < 3 and not everything and len(spots) < 12:
                    continue
                middle = np.median(spots, axis=0) if where is None else where
                print(f"{group:11} {name:28} x {other:30} deep {deep:5.1f}  edges {len(spots):4}  at {middle.round().astype(int).tolist()}")
                found += 1
    print(f"{found} pairs")
