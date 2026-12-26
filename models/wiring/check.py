"""Checks the looms: files, how well they lie on the photos, and what they run through.

Usage, from the project folder: tools/heavy ~/.venvs/taunus-systems/bin/python models/wiring/check.py [--no-crossings]

"On the photos" compares the looms with the lines drawn by hand in the photos (SEEN in measurements.py): the mean and the
largest distance, in millimetres at the loom. "Runs through" lists the parts that a loom goes through or pokes into; what
is meant to be so is in MEANT. Needs numpy, scipy and trimesh with embree.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
from photos import Photo  # noqa: E402

del sys.modules["measurements"]          # those of the body, which photos.py needs
sys.path.insert(0, str(HERE))
import measurements as M  # noqa: E402
import shapes  # noqa: E402
from build import slack  # noqa: E402

GROUPS = {"body": "body/taunus-coupe.glb", "engine": "engine/engine.glb", "accessories": "accessories/accessories.glb", "systems": "systems/systems.glb", "front": "front/front.glb",
          "drivetrain": "drivetrain/drivetrain.glb", "inside": "inside/inside.glb", "structure": "structure/structure.glb"}
# (loom, other part): the loom ends at it, goes through its opening, or the part is itself wiring
MEANT = [
    ("relay|horns", "headlamp-relay|horn"), ("lamps", "headlamp|indicator|fog|lamp-panel|front-panel|grille"), ("fan", "heater"), ("regulator", "voltage-regulator"), ("starter", "starter"), ("alternator", "alternator"),
    ("battery", "battery"), ("ac-clutch", "ac-"), ("washer", "washer"), ("senders", "oil-pressure-switch|temperature"), ("coil", "ignition-coil"), ("gearbox", "reverse-light"), ("fuse|dashboard", "fuse"), ("strap", "bell-housing"),
    ("column", "column|stalk|ignition"), ("instruments", "instrument"), ("dash-switches", "switch|lighter|lamp|dimmer|dash|flasher|wiper-relay"), ("console", "radio|heater-(control|blower-r)|ac-|console|gauge|voltmeter"), ("brake-light", "brake-light"),
    ("door", "door-(switch|speaker|frame|inner|seal)|(driver|passenger)-door"), ("roof", "roof|crash-pad|cowl|door-frame|rear-fender|interior-lamp"), ("sill|tail", "tail-lamp"), ("plate", "bumper|plate|rear-panel"), ("tank", "fuel-sender"),
    ("rear-window", "rear-window|rear-fender|heated-window"), ("speakers", "rear-shelf"), ("", "boot-well|engine-earth-strap"), ("driver|dashboard|bulkhead|cables-coil|coil|fuse", "bulkhead"), ("lamps|horns", "radiator-support|inner-wing"),
    ("plate", "rear-beam"), ("tank", "floor-boot"),
]
# Here the looms are measured, and the other part stands beside its place in the photos or on the scan
OFF = {
    "accessories:oil-pressure-gauge": "the sender stands 33 mm too high: photos 161611, 161615 and 161617",
    "systems:brake-pipe-front-right": "the pipe lies on the loom, up to 11 mm higher: photos 161704, 161708 and 161642",
    "systems:wiper-motor-cover": "its top is 10 to 20 mm above the scan",
    "systems:heater-case": "its front upper edge is 10 to 14 mm in front of the scan",
}


def paths(entry):
    for kind, radius, points in entry["runs"]:
        yield kind, radius, shapes.curve(points, 0 if kind == "braid" else slack(radius, entry["exact"]), 6, 12)


def plugs(entry):
    """The plugs at the ends, as short thick runs."""
    for what, at, way, *rest in entry["extras"]:
        if what == "plug":
            width, height, length = rest[0]
            half = shapes.unit(way) * (length / 2 - 1)
            yield "plug", min(width, height) / 2, np.array([at - half, at + half])


def files():
    faults = []
    looms = json.loads((HERE / "wiring.json").read_text())["parts"]
    scene = trimesh.load(HERE / "wiring.glb", process=False)
    nodes = {n.rsplit("_", 1)[0] if re.search(r"_\d+$", n) else n for n in scene.graph.nodes_geometry}
    nodes |= {str(scene.graph.transforms.parents.get(n)) for n in scene.graph.nodes_geometry}
    faults += [f"no node for {n}" for n in looms if n not in nodes]
    triangles = sum(len(g.faces) for g in scene.geometry.values())
    guide = {p["id"] for f in ("engine", "chassis", "body") for p in json.loads((ROOT / f"docs/guide/{f}.json").read_text())["parts"]}
    for name, part in looms.items():
        if part["id"] not in guide:
            faults.append(f"{name}: the guide has no part {part['id']}")
        for c in part["catalogue"]:
            page = json.loads((ROOT / f"docs/catalogue/data/p{c['page']:03d}.json").read_text())
            if c["fig"] not in {x["n"] for x in page["callouts"]}:
                faults.append(f"{name}: catalogue page {c['page']} has no number {c['fig']}")
        if part["exact"] not in ("manual", "catalogue", "scan", "drawing", "estimated") or not part["source"]:
            faults.append(f"{name}: where does its place come from?")
    print(f"{len(looms)} looms, {triangles} triangles (at most 120000), {len(faults)} faults")
    print("\n".join(faults))


def on_the_photos():
    every = {e["node"]: e for e in M.LOOMS}
    print("\nOn the photos            lines  mean  largest, mm")
    everything = []
    for node, lines in M.SEEN.items():
        runs = [shapes.evenly(p, 1.5) for _, _, p in paths(every[node])]
        found = []
        for time, drawn in lines:
            photo, drawn = Photo(time), np.asarray(drawn, float)
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(drawn, axis=0), axis=1))]
            drawn = np.stack([np.interp(np.linspace(0, s[-1], 40), s, drawn[:, k]) for k in (0, 1)], 1)
            best = []
            for run in runs:
                spots, depth = photo.project(run / 1000)
                away = np.where(depth > .05, np.linalg.norm(drawn[:, None] - spots[None], axis=2), 1e9)
                k = away.argmin(1)
                best.append(away[np.arange(len(drawn)), k] * depth[k] * 1000 / photo.focal)
            best = np.min(best, axis=0)
            found.append(best)
        found = np.concatenate(found)
        everything.append(found)
        print(f"{node:26} {len(lines):3}  {found.mean():5.1f} {found.max():5.1f}")
    everything = np.concatenate(everything)
    print(f"{'all':26}      {everything.mean():5.1f} {everything.max():5.1f}   within 5 mm: {(everything < 5).mean():.0%}, within 10 mm: {(everything < 10).mean():.0%}")


def crossings():
    """What the looms run into. The skin of a loom may touch a sheet or press 3 mm into it, as a real one gives way."""
    print("\nRuns through (a plate or a wall), or pokes into (millimetres)")
    found = {}
    for group, file in GROUPS.items():
        if not (HERE.parent / file).exists():
            print(f"{group}: not there yet")
            continue
        scene = trimesh.load(HERE.parent / file, process=False)
        names = sorted(scene.graph.nodes_geometry)
        pieces = [trimesh.Trimesh(trimesh.transform_points(scene.geometry[key].vertices, place) * 1000, scene.geometry[key].faces, process=False) for place, key in map(scene.graph.get, names)]
        owner = np.repeat(np.arange(len(pieces)), [len(p.faces) for p in pieces])
        solid = trimesh.util.concatenate(pieces)
        ray = RayMeshIntersector(solid)
        for entry in M.LOOMS:
            allowed = {i for i, n in enumerate(names) if any(re.search(a, entry["node"]) and re.search(b, n) for a, b in MEANT)}
            for kind, radius, path in [*paths(entry), *plugs(entry)]:
                path = shapes.evenly(path, 3)
                steps = np.diff(path, axis=0)
                long = np.linalg.norm(steps, axis=1)

                def told(i, deep, what, at):
                    key = entry["node"], f"{group}:{names[i]}"
                    if i not in allowed and deep > found.get(key, (3.0,))[0]:
                        found[key] = deep, what, at.round().astype(int).tolist()

                # its middle line goes through a surface, and 12 mm before and behind lie on different sides of it
                hits, which, face = ray.intersects_location(path[:-1], steps / long[:, None], multiple_hits=True)
                near = np.linalg.norm(hits - path[which], axis=1) <= long[which]
                for hit, k, f in zip(hits[near], which[near], face[near]):
                    normal = solid.face_normals[f]
                    before, after = path[max(0, k - 4)], path[min(len(path) - 1, k + 5)]
                    height = np.dot([before - hit, after - hit], normal)
                    told(owner[f], 999.0 if height[0] * height[1] < 0 and np.abs(height).min() > min(radius, 4) else radius + np.abs(height).min(), "through", hit)
                # its skin pokes through a surface beside it
                side, up = shapes.frames(path)
                turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
                ways = (np.cos(turns)[:, None, None] * side + np.sin(turns)[:, None, None] * up).reshape(-1, 3)
                starts = np.tile(path, (len(turns), 1))
                hits, which, face = ray.intersects_location(starts, ways, multiple_hits=False)
                deep = radius - np.linalg.norm(hits - starts[which], axis=1)
                for k in np.flatnonzero(deep > 3):
                    told(owner[face[k]], deep[k], "into", hits[k])
    for (node, part), (deep, what, at) in sorted(found.items(), key=lambda x: -x[1][0]):
        print(f"  {node:26} {part:44} {'through' if deep > 900 else f'{deep:4.0f} mm'}  at {at}  {OFF.get(part, '')}")
    print(f"{len(found)} pairs")


if __name__ == "__main__":
    files()
    on_the_photos()
    if "--no-crossings" not in sys.argv:
        crossings()
