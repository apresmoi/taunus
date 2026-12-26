"""Checks accessories.glb: its description, its distance from the scan, how far its outlines are off in the photos, and
whether parts run through the engine or each other.

Usage: ../../tools/heavy ~/.venvs/taunus-accessories/bin/python check.py [other.glb ...]

Other groups' models named on the command line are tested for parts that run through this group's. Writes check.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

import belts                                                     # these before models/frame.py puts other folders in front
import measurements as M
import views
from shapes import belt_loop

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
FIELDS = {"name", "es", "id", "catalogue", "material", "exact", "source", "explode", "step"}
# Parts that belong inside or through others, or whose twin in the engine model is to be hidden.
TWINS = {"crankshaft-pulley", "pulley-bolt", "distributor", "oil-filter"}
# Where a part is meant to reach into the engine: threads, plugs, gears, push fits. The engine model has no holes for them.
BOLTED = ("cylinder-block", "cylinder-head")
MEANT = {"exhaust-flange-bolts": BOLTED, "intake-manifold-bolts": BOLTED, "battery-cable-negative": BOLTED, "alternator-bracket": BOLTED, "pump-bracket": BOLTED,
         "ac-compressor-bracket": (*BOLTED, "head-gasket"), "ac-compressor-bracket-rear": BOLTED, "oil-pressure-gauge": BOLTED, "oil-filter": BOLTED, "temperature-gauge": BOLTED, "oil-separator": BOLTED,
         "dipstick-tube": (*BOLTED, "oil-pan"), "water-pump": BOLTED, "water-pump-shaft": BOLTED, "distributor-clamp": BOLTED, "distributor-housing": (*BOLTED, "distributor-gear"),
         "distributor-shaft": (*BOLTED, "distributor-gear"), "fuel-pump": ("cylinder-block", "auxiliary-shaft", "auxiliary-bearing-rear"), "starter-drive": ("ring-gear",),
         "crankshaft-pulley": ("crankshaft", "belt-guide-front", "crankshaft-sprocket"), **{f"spark-plug-lead-{k}": (f"spark-plug-{k}",) for k in (1, 2, 3, 4)}}
PHOTOS = ("151019", "151105", "151118", "151122", "161547", "161549", "161553", "161611", "161615", "161617", "161622", "161630", "161658", "161704", "161727", "161758", "161812", "162003", "162006", "162016", "162022", "162024",
          "161903", "161923", "161934", "161940")

PAD = 40                                                         # pixels an outline may be moved

SCANNED = {"Air filter": ["air-filter"], "Battery": ["battery"], "Ignition coil": ["ignition-coil"], "Exhaust headers": ["exhaust"], "A/C compressor": ["ac-c", "ac-p", "ac-belt", "ac-s", "ac-d"],
           "A/C receiver-drier": ["ac-receiver", "ac-liquid", "ac-condenser-pipe"], "Spark plug wires": ["spark-plug-lead"], "Power steering belt and pulley": ["steering"]}


def load(path):
    """Every node of a .glb file as a mesh in the car's frame, metres."""
    scene = trimesh.load(path, process=False)
    out = {}
    for node in scene.graph.nodes_geometry:
        place, geometry = scene.graph[node]
        mesh = scene.geometry[geometry].copy()
        mesh.apply_transform(place)
        out[node] = mesh
    return out


def depth_inside(points, mesh, rays):
    """How deep points lie inside a closed mesh, in metres; 0 outside. A point counts as inside if most rays from it leave through odd numbers of walls."""
    box = mesh.bounds
    near = np.all((points > box[0]) & (points < box[1]), axis=1)
    votes = np.zeros(len(points))
    closest = np.full(len(points), np.inf)
    for d in np.array([[1, .02, .01], [-1, .03, .02], [.02, 1, .03], [.01, -1, .02], [.03, .01, 1], [.02, .03, -1]]):
        d = d / np.linalg.norm(d)
        p = points[near]
        if not len(p):
            break
        hits, index, _ = rays.intersects_location(p, np.broadcast_to(d, p.shape), multiple_hits=True)
        count = np.bincount(index, minlength=len(p))
        far = np.linalg.norm(hits - p[index], axis=1) if len(hits) else np.zeros(0)
        first = np.full(len(p), np.inf)
        np.minimum.at(first, index, far)
        votes[near] += count % 2
        closest[near] = np.minimum(closest[near], first)
    return np.where(votes >= 4, closest, 0)


def cuts(parts, others):
    """Where a part's edges cut through the surfaces of others. Hollow parts such as the valve cover have no inside for
    depth_inside() to find. How deep: the shorter of an edge's two ends, measured square to the surface it cuts."""
    others = {n: (m, RayMeshIntersector(m)) for n, m in others.items()}
    found = {}
    for name, mesh in parts.items():
        edge = mesh.vertices[mesh.edges_unique]
        long = np.linalg.norm(edge[:, 1] - edge[:, 0], axis=1)
        edge, long = edge[long > 1e-6], long[long > 1e-6]
        for other, (m, rays) in others.items():
            near = np.all((edge.max(1) >= m.bounds[0]) & (edge.min(1) <= m.bounds[1]), axis=1)
            if not near.any():
                continue
            start, end, far = edge[near, 0], edge[near, 1], long[near]
            place, index, face = rays.intersects_location(start, (end - start) / far[:, None], multiple_hits=True)
            if not len(place):
                continue
            cut = np.linalg.norm(place - start[index], axis=1) < far[index]
            place, index, across = place[cut], index[cut], m.face_normals[face[cut]]
            deep = np.minimum(*(np.abs(((side[index] - place) * across).sum(1)) for side in (start, end)))
            if (deep > .0015).any():
                found[(name, other)] = (deep.max() * 1000, (deep > .0015).sum())
    return found


def through_engine(parts):
    path = HERE.parent / "engine/engine.glb"
    if not path.exists():
        print("No engine model yet.")
        return {}
    return cuts(parts, {n: m for n, m in load(path).items() if n not in TWINS})


def offsets(glb):
    """How far each part's outline has to be moved in a photo to lie on the strongest edges, in millimetres."""
    import cv2
    group = views.Scene().add(glb).ready()
    engine = HERE.parent / "engine/engine.glb"
    all_ = views.Scene().add(glb)
    if engine.exists():
        all_.add(engine, skip=views.TWINS)
    all_.ready()
    scan = trimesh.load(PROJECT / "web/public/cars/1983-gt-coupe/private/scan/engine-bay.glb", process=False).to_geometry()
    sys.path.append(str(HERE.parent))
    frame = frame_module()
    rays = RayMeshIntersector(trimesh.Trimesh(frame.scan_to_car(scan.vertices), scan.faces, process=False))
    found = {}
    for time in PHOTOS:
        shot = views.photo(time)
        width = shot.width // 2
        start, way, shape = views.rays(shot, width)
        _, part, far = all_.cast(start, way)
        part, far = part.reshape(shape), far.reshape(shape)
        hidden = np.zeros(shape, bool)
        if not "161857" <= time <= "161943":                     # what else stands in the way, as the scan knows it
            hit, index, _ = rays.intersects_location(start, way, multiple_hits=False)
            depth = np.full(len(start), np.inf)
            depth[index] = np.linalg.norm(hit - start[index], axis=1)
            hidden = depth.reshape(shape) < far - .012
        picture = cv2.GaussianBlur(np.asarray(shot.picture(.5).resize(shape[::-1])).astype(np.float32), (0, 0), 1.2)
        gx, gy = (cv2.Sobel(picture, cv2.CV_32F, *d, ksize=3) for d in ((1, 0), (0, 1)))
        edges = [np.minimum(np.abs(gx * np.cos(q) + gy * np.sin(q)).max(2), 160) for q in np.arange(8) * np.pi / 8]      # strength of the edges that face each of eight ways
        edges = [cv2.copyMakeBorder(e.astype(np.float32), PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE) for e in edges]
        for k, name in enumerate(all_.names):
            if name not in group.names:
                continue
            mask = part == k
            if mask.sum() < 400:
                continue
            soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2)
            nx, ny = cv2.Sobel(soft, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(soft, cv2.CV_32F, 0, 1, ksize=3)
            rim = np.zeros(shape, bool)
            for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
                beside, beyond = np.roll(part, step, axis), np.roll(far, step, axis)
                rim |= mask & (beside != k) & (beyond > far + .003)      # its own edge, not one of something in front of it
            rim[:3], rim[-3:], rim[:, :3], rim[:, -3:] = False, False, False, False
            y, x = np.nonzero(rim & ~hidden)
            if len(x) < 90:
                continue
            turn = np.round(np.arctan2(ny[y, x], nx[y, x]) / np.pi * len(edges)).astype(int) % len(edges)
            per_mm = shot.focal * width / shot.width / float(np.median(far[y, x])) / 1000
            reach = int(min(14 * per_mm, PAD))
            y0, y1, x0, x1 = y.min(), y.max() + 1, x.min(), x.max() + 1
            score = 0
            for t in np.unique(turn):
                rim = np.zeros((y1 - y0, x1 - x0), np.float32)
                rim[y[turn == t] - y0, x[turn == t] - x0] = 1
                score = score + cv2.matchTemplate(edges[t][y0 - reach + PAD:y1 + reach + PAD, x0 - reach + PAD:x1 + reach + PAD], rim, cv2.TM_CCORR)
            score, shifts = score / len(x), np.arange(-reach, reach + 1)
            clear = (score.max() - np.median(score)) / (score.std() + 1e-6)
            if clear < 3.2:
                continue
            i, j = np.nonzero(score >= score.max() - .06 * (score.max() - np.median(score)))      # along a straight hose many shifts are equal: the nearest counts
            found.setdefault(name, {})[time] = round(float(np.hypot(shifts[i], shifts[j]).min() / per_mm), 1)
    return found


def frame_module():
    sys.modules.pop("measurements", None)
    import frame
    return frame


def surface(mesh, step=.0025):
    """Points all over a part, about 2.5 mm apart: corners alone would miss long edges that cross a thin hose."""
    count = int(np.clip(mesh.area / step ** 2, 300, 60000))
    return np.vstack([trimesh.sample.sample_surface(mesh, count, seed=0)[0], mesh.vertices])


def through_each_other(parts, others=None):
    """How deep parts reach into each other, or into those of another group, both ways; from 1.5 mm."""
    same = others is None
    others = parts if same else others
    points = {n: surface(m) for n, m in parts.items()}
    solid = {n: RayMeshIntersector(m) for n, m in parts.items()}
    found = {}
    for b, other in others.items():
        near = [n for n, m in parts.items() if not (same and n == b) and np.all(m.bounds[0] <= other.bounds[1]) and np.all(m.bounds[1] >= other.bounds[0])]
        if not near:
            continue
        rays = solid[b] if same else RayMeshIntersector(other)
        there = points[b] if same else surface(other)
        for a in near:
            for name, inside, p, mesh, r in ((a, b, points[a], other, rays), (b, a, there, parts[a], solid[a])):
                deep = depth_inside(p, mesh, r)
                if (deep > .0015).any():
                    found[(name, inside)] = (deep.max() * 1000, (deep > .0015).sum())
    return found


def scan_distance(parts, names):
    """Distance from the scan's surface to each part, for the parts that the scan shows. A single wrong spot shows in the last 5 % only."""
    sys.path.append(str(HERE.parent))
    frame = frame_module()
    scan = trimesh.load(PROJECT / "web/public/cars/1983-gt-coupe/private/scan/engine-bay.glb", process=False).to_geometry()
    points = frame.scan_to_car(scan.triangles_center)
    ids = np.fromfile(PROJECT / "web/public/cars/1983-gt-coupe/private/scan/parts.bin", np.uint8)
    labels = [p["name"] for p in json.loads((PROJECT / "web/public/cars/1983-gt-coupe/private/scan/parts.json").read_text())]
    result = {}
    for label, keys in names.items():
        chosen = [parts[k] for k in parts if any(k.startswith(q) for q in keys)]
        p = points[ids == labels.index(label)]
        mesh = trimesh.util.concatenate(chosen)
        distance = trimesh.proximity.closest_point(mesh, p[:: max(1, len(p) // 1500)])[1] * 1000
        result[label] = [round(float(q), 1) for q in np.percentile(distance, (50, 80, 95))]
        print(f"  {label:32} half of its surface within {result[label][0]:4.1f} mm, 80 % within {result[label][1]:4.1f} mm, 95 % within {result[label][2]:4.1f} mm")
    return result


def main():
    parts = load(HERE / "accessories.glb")
    about = json.loads((HERE / "accessories.json").read_text())["parts"]
    total = sum(len(m.faces) for m in parts.values())
    print(f"{len(parts)} nodes, {total} triangles")
    assert set(parts) == set(about), set(parts) ^ set(about)
    assert all(set(v) == FIELDS for v in about.values())
    assert total < 300_000
    kinds = {}
    for v in about.values():
        kinds[v["exact"]] = kinds.get(v["exact"], 0) + 1
    print("sizes from:", kinds)
    report = {"sizes from": kinds}
    print("distance from the scan:")
    report["distance from the scan (half, 80 %, 95 %), mm"] = scan_distance(parts, SCANNED)
    print("length of the belts round their pulleys, and as printed on them:")
    report["belts (round the pulleys, printed), mm"] = {n: [round(belt_loop(c)[1]), M.BELT_LENGTH[n]] for n, c in (("fan", belts.FAN), ("ac", belts.AC), ("steer", belts.STEER))}
    print(" ", report["belts (round the pulleys, printed), mm"])
    print("parts that run through the engine by mistake (depth, edges that cut through):")
    bad = {k: v for k, v in through_engine(parts).items() if k[1] not in MEANT.get(k[0], ())}
    for (name, other), (deep, edges) in sorted(bad.items(), key=lambda q: -q[1][0]):
        print(f"  {name:32} in {other:28} {deep:5.1f} mm {edges:5}")
    report["through the engine"] = [[*k, round(v[0], 1)] for k, v in bad.items()]
    print("parts that share room with each other:")
    for (a, b), (deep, count) in sorted(through_each_other(parts).items(), key=lambda q: -q[1][0]):
        if deep > 2.5:
            print(f"  {a:32} in {b:28} {deep:5.1f} mm {count:5}")
    for path in sys.argv[1:]:
        print(f"parts that share room with {path}:")
        others = load(path)
        for (a, b), (deep, count) in sorted(through_each_other(parts, others).items(), key=lambda q: -q[1][0]):
            print(f"  {a:32} in {b:28} {deep:5.1f} mm {count:5}")
    print("offset of the outlines in the photos, mm:")
    off = offsets(HERE / "accessories.glb")
    for name, by_photo in sorted(off.items(), key=lambda q: np.median(list(q[1].values()))):
        print(f"  {name:32} {np.median(list(by_photo.values())):5.1f}   {by_photo}")
    report["offset in the photos, mm"] = off
    (HERE / "check.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
