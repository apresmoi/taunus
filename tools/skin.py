"""Measures the outer shape of the bodies for crashes (web/src/sim/skin.ts): a few hundred points of their skin, from the
models of the coupe and the saloon.

    python3 tools/skin.py

Each point is in centimetres in the axes of the models: left of the middle, up from the road, ahead of midway between the
wheels. Those on the right are the same mirrored. Needs numpy and trimesh.
"""
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
BODIES = {
    "coupe": ROOT / "cars/1983-gt-coupe/models/body/taunus-coupe.glb",
    "saloon": ROOT / "cars/1981-ghia-saloon/models/body/saloon.glb",
}
# What stands off the body and breaks off before that is touched, and what lies within it
LOOSE = ("aerial", "front-plate", "rear-plate", "driver-door-mirror", "passenger-door-mirror", "wiper", "exhaust", "hood-rod", "boot-well")
STEP = 0.02  # metres of a pixel of the maps
LOW, HIGH = np.array([-1.0, -0.02, -2.45]), np.array([1.0, 1.45, 2.25])
ACROSS = (0.1, 0.3, 0.5, 0.7)


def surfaces(path):
    """Points all over the sheets, dense enough to leave no pixel of a map empty."""
    scene = trimesh.load(path)
    chance = np.random.default_rng(1)
    for name in sorted(scene.graph.nodes_geometry):
        if name.startswith(LOOSE):
            continue
        place, shape = scene.graph[name]
        corners = trimesh.transform_points(scene.geometry[shape].triangles.reshape(-1, 3), place).reshape(-1, 3, 3)
        one, two = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
        area = np.linalg.norm(np.cross(one, two), axis=1) / 2
        which = np.repeat(np.arange(len(corners)), np.maximum(3, np.ceil(3 * area / STEP**2)).astype(int))
        share = chance.random((len(which), 2))
        over = share.sum(1) > 1
        share[over] = 1 - share[over]
        yield corners[which, 0] + share[:, :1] * one[which] + share[:, 1:] * two[which]


def outermost(points, axis, sign):
    """How far out the body reaches along an axis, seen from there."""
    a, b = [(1, 2), (0, 2), (0, 1)][axis]
    size = ((HIGH - LOW) / STEP).astype(int) + 1
    farthest = np.full((size[a], size[b]), -np.inf)
    i, j = (((points[:, k] - LOW[k]) / STEP + 0.5).astype(int) for k in (a, b))
    inside = (i >= 0) & (i < size[a]) & (j >= 0) & (j < size[b])
    np.maximum.at(farthest, (i[inside], j[inside]), sign * points[inside, axis])

    def at(one, two):
        i, j = int(round((one - LOW[a]) / STEP)), int(round((two - LOW[b]) / STEP))
        around = farthest[max(0, i - 1) : i + 2, max(0, j - 1) : j + 2]
        around = around[np.isfinite(around)]
        return sign * float(np.median(around)) if len(around) else None

    return at


def measure(path):
    points = np.concatenate(list(surfaces(path)))
    points[:, 0] = np.abs(points[:, 0])
    front, rear, side, top = (outermost(points, *look) for look in ((2, 1), (2, -1), (0, 1), (1, 1)))
    row = lambda *corners: [[round(100 * value) for value in corner] for corner in corners if None not in corner]
    lengths = np.arange(-2.04, 1.9, 0.24)
    glass = np.arange(-1.02, 0.45, 0.28)
    return {
        "bumper": row(*((x, 0.47, front(x, 0.47)) for x in (*ACROSS, 0.8))),
        "valance": row(*((x, 0.3, front(x, 0.3)) for x in ACROSS)),
        "grille": row(*((x, 0.64, front(x, 0.64)) for x in ACROSS)),
        "lip": row(*((x, 0.76, front(x, 0.76)) for x in ACROSS)),
        "tail": row(*((x, 0.57, rear(x, 0.57)) for x in (*ACROSS, 0.8))),
        "apron": row(*((x, 0.42, rear(x, 0.42)) for x in ACROSS)),
        "panel": row(*((x, 0.76, rear(x, 0.76)) for x in ACROSS)),
        "sill": row(*((0.78, 0.26, z) for z in lengths if abs(z) < 0.9)),
        "wheel": row(*((0.81, y, axle + z) for axle in (1.289, -1.289) for y, z in ((0.14, 0), (0.3, 0.24), (0.3, -0.24)))),
        "door": row(*((max(0.8, side(0.52, z)), 0.52, z) for z in lengths)),
        "belt": row(*((side(0.76, z), 0.76, z) for z in lengths)),
        "window": row(*((side(y, z), y, z) for y in (0.98, 1.18) for z in glass)),
        "hood": row(*((x, top(x, z), z) for x in ACROSS for z in (1.72, 1.48, 1.24, 1.0))),
        "windscreen": row(*((x, top(x, z), z) for x in (0.1, 0.32, 0.54) for z in (0.68, 0.5, 0.32))),
        "roof": row(*((x, top(x, z), z) for x in (0.1, 0.32, 0.52) for z in (0.12, -0.12, -0.36, -0.6, -0.84))),
        "deck": row(*((x, top(x, z), z) for x in (0.1, 0.32, 0.54, 0.7) for z in (-1.1, -1.34, -1.58, -1.82, -2.06))),
        "floor": row(*((x, 0.2, z) for x in (0.15, 0.5) for z in (1.75, 1.0, 0.7, 0.4, 0.1, -0.2, -0.5, -0.8, -1.7, -2.0)), (0, 0.14, 1.3), (0.1, 0.19, -1.29)),
    }


if __name__ == "__main__":
    bodies = {name: measure(path) for name, path in BODIES.items()}
    lines = [f'  "{name}": {{\n' + ",\n".join(f'    "{part}": {json.dumps(points)}' for part, points in body.items()) + "\n  }" for name, body in bodies.items()]
    (ROOT / "web/src/sim/skin.json").write_text("{\n" + ",\n".join(lines) + "\n}\n")
    print({name: 2 * sum(map(len, body.values())) for name, body in bodies.items()})
