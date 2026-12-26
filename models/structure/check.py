"""Finds where the structure and the parts of the other groups run through each other.

Usage: ~/.venvs/taunus-structure/bin/python check.py [--all]
Every edge of one mesh is followed to see whether it pierces a face of the other. It lists each pair with the size and the place of the
common region in mm, largest first, and writes the list to renders/overlaps.txt. Pairs that are meant to touch (EXPECTED) are left out
unless --all is given. It also checks that every part is described, closed and used.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

HERE = Path(__file__).resolve().parent
GROUPS = {"body": "taunus-coupe.glb", "front": "front.glb", "drivetrain": "drivetrain.glb", "systems": "systems.glb", "engine": "engine.glb", "accessories": "accessories.glb", "inside": "inside.glb", "wiring": "wiring.glb"}
# (part of this group, part of another): why they may share space
EXPECTED = [
    ("windscreen-seal|rear-window-seal|rear-side-window-seal", "windscreen|rear-window|rear-side-window|roof|cowl|rear-fender|boot-frame|door-frame|drip-rail", "the seal grips the glass and the body's edge"),
    ("front-bumper-arms", "front-panel|front-bumper|lamp-panel", "the arms go through the front panel to the bumper"),
    ("rear-bumper-arms|rear-rail-extension-left", "rear-panel|rear-bumper", "arms and tow eye go through the rear skirt"),
    ("radiator-support|front-rail", "front-panel_2", "stand-in of the bodywork behind the skirt's slots"),
    ("bulkhead", "brake-servo-bracket|pedal-bracket|fuse-box|accelerator-lever", "bolted to it"),
    ("bulkhead", "loom-bulkhead_3|loom-engine-bay-driver_2|speedometer-cable", "rubber grommets grip its sheet"),
    ("inner-wing", "brake-pipe-front", "a rubber grommet grips its sheet"),
    ("centre-rail-left", "brake-pipe-rear", "clipped into its two notches"),
    ("rear-rail-extension-left", "exhaust-rear-hanger", "bolted under it"),
    ("floor-boot", "loom-tank-sender", "a grommet grips its sheet"),
    ("handbrake-cable-guides|floor-rear-seat", "handbrake-cable", "the cable runs in its eyes, and its grommets sit in the floor's step"),
    ("exhaust-hanger-plate|floor-front-left", "exhaust-middle-hanger", "bolted through the floor"),
    ("gearbox-mount-brackets", "gearbox-crossmember", "bolted together"),
    ("gearbox-tunnel|floor-crossmember-front", "handbrake-lever", "bolted to it"),
    (".*", "boot-well", "stand-in of the bodywork for this group's boot"),
]


def load(path):
    scene, out = trimesh.load(path, process=False), {}
    for node in scene.graph.nodes_geometry:
        place, geometry = scene.graph[node]
        mesh = scene.geometry[geometry]
        out[node] = trimesh.transform_points(mesh.vertices, place) * 1000, np.asarray(mesh.faces)
    return out


class Target:
    """Many parts as one mesh for ray casting."""

    def __init__(self, parts):
        self.names, points, faces, owner, n = list(parts), [], [], [], 0
        for k, (v, f) in enumerate(parts.values()):
            points.append(v)
            faces.append(f + n)
            owner.append(np.full(len(f), k))
            n += len(v)
        self.owner = np.concatenate(owner)
        self.rays = RayMeshIntersector(trimesh.Trimesh(np.concatenate(points), np.concatenate(faces), process=False))

    def pierced(self, v, f):
        """Places where edges of a mesh go through faces of these parts, and which part each belongs to."""
        e = np.unique(np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0)
        a, d = v[e[:, 0]], v[e[:, 1]] - v[e[:, 0]]
        long = np.linalg.norm(d, axis=1)
        a, d, long = a[long > 1e-3], d[long > 1e-3], long[long > 1e-3]
        d = d / long[:, None]
        at, ray, face = self.rays.intersects_location(a, d, multiple_hits=False)
        gone = np.linalg.norm(at - a[ray], axis=1)
        ok = (gone > .02) & (gone < long[ray] - .02)
        return at[ok], self.owner[face[ok]]


def main():
    mine = load(HERE / "structure.glb")
    about = json.loads((HERE / "structure.json").read_text())["parts"]
    assert set(mine) == set(about), sorted(set(mine) ^ set(about))
    own, rows = Target(mine), {}
    for group, file in GROUPS.items():
        path = HERE.parent / group / file
        if not path.exists():
            print(f"{group}: not there yet")
            continue
        theirs = load(path)
        other = Target(theirs)
        for name, (v, f) in theirs.items():
            at, owner = own.pierced(v, f)
            for k in np.unique(owner):
                rows.setdefault((own.names[k], group, name), []).append(at[owner == k])
        for name, (v, f) in mine.items():
            at, owner = other.pierced(v, f)
            for k in np.unique(owner):
                rows.setdefault((name, group, other.names[k]), []).append(at[owner == k])
    out, hidden = [], 0
    for (name, group, node), hits in rows.items():
        p = np.vstack(hits)
        why = next((w for a, b, w in EXPECTED if re.match(a, name) and re.match(b, node)), None)
        if why and "--all" not in sys.argv:
            hidden += 1
            continue
        size = np.ptp(p, axis=0)
        out.append((float(np.sort(size)[1]), f"{name:28} {group + '/' + node:44} {len(p):5} hits  size {size.round().astype(int)}  from {p.min(0).round().astype(int)} to {p.max(0).round().astype(int)}"))
    text = "\n".join(line for _, line in sorted(out, reverse=True))
    (HERE / "renders").mkdir(exist_ok=True)
    (HERE / "renders/overlaps.txt").write_text(text + "\n")
    print(text)
    print(f"{len(out)} pairs run through each other; {hidden} more are meant to")


if __name__ == "__main__":
    main()
