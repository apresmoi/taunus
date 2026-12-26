"""Checks the front end: names and sizes of the files, the hubs' place, and that no part goes through another, at rest, over the
suspension's travel and at full steering lock.

Usage, from the project's folder: tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/check.py [rest] [neighbours]

With "neighbours" the front end is also tested against the other groups' models, with the body's wheel and tyre turning on the hub.
Most of the bodywork, the wheel and the tyre are open sheets without an inside: for these it tells where the surfaces cut each other.

Two parts count as going through each other when they share a layer thicker than DEPTH. Contacts of rubber (bushes, gaiters, boots,
hoses), which gives way in the real car, are listed apart; the steel in the same parts counts as metal.
"""
import json
import struct
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import manifold3d as mf  # noqa: E402

import brakes  # noqa: E402
import kinematics as K  # noqa: E402
import measurements as M  # noqa: E402
from build_front import pieces  # noqa: E402
from parts import MOVES, PARTS  # noqa: E402
from shapes import Mesh, mirrored, unit, vec  # noqa: E402

DEPTH, VOLUME = .25, 15.                       # mm, mm3
MIRROR = np.diag([-1., 1, 1, 1])


def shells(mesh):
    """The closed skins a mesh is made of, as solids."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = mesh.welded()
    f = m.faces
    n, label = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(m.points),) * 2), directed=False)
    out, lost = [], 0
    for k in np.unique(label[f[:, 0]]):
        part = f[label[f[:, 0]] == k]
        used, index = np.unique(part, return_inverse=True)
        try:
            out.append(mf.Manifold(mf.Mesh(vert_properties=m.points[used].astype(np.float32), tri_verts=index.reshape(-1, 3).astype(np.uint32))))
        except mf.ManifoldError:                      # not closed: leave it out and say so
            lost += len(part)
    return out, lost


def placed(rise=0., rack=0., both=True):
    """Every piece of every part in a pose: (node, piece, mesh in place)."""
    left, right = K.pose(rise, rack), K.pose(rise, -rack)
    out = []
    for name, spec in PARTS.items():
        for move, mesh in pieces(name):
            own, soft = move.split(":")[0] or MOVES.get(name, "fixed"), move.endswith(":rubber")
            for side, pose in (("left", left), ("right", right)) if spec["sides"] == "pair" and both else (("left", left),):
                if own == "fixed":
                    m = mesh
                elif own == "spring":
                    m = K.squeeze(mesh, (K.SPRING[0], K.SPRING[1]), (K.go(pose["lower-arm"], K.SPRING[0]), K.SPRING[1]), pose["lower-arm"])
                elif own == "gaiter":
                    m = K.stretch(mesh, M.GAITER[0] - 4, M.GAITER[1] - 12, pose["rod"])
                elif own == "hose":
                    k = pose["knuckle"]
                    m = brakes.brake_hose(end=K.go(k, brakes.HOSE_TO), away=k[:3, :3] @ brakes.HOSE_AWAY)[move] if (rise or rack) else mesh
                elif own == "bar":                            # it twists between its two bushes when the sides stand at different heights
                    t = np.clip(mesh.points[:, :1] / M.BAR_BUSH / 2 + .5, 0, 1)
                    m = Mesh(t * mesh.moved(left[own]).points + (1 - t) * mesh.moved(right[own]).points, mesh.faces)
                elif own == "boot":
                    joint = pose["upper-arm" if "upper" in name else "lower-arm"]
                    m = mesh.moved(joint)
                else:
                    m = mesh.moved(pose[own])
                node = f"{name}-{side}" if spec["sides"] == "pair" else name
                out.append((node, own + ":rubber" * soft, mirrored(m) if side == "right" else m))
    return out


def touching(items):
    """Pairs of parts that share more than a film: (thickness, volume, node, node, piece, piece, place)."""
    solids, found, lost = [], [], []
    for node, piece, mesh in items:
        some, bad = shells(mesh)
        if bad:
            lost.append(f"{node}/{piece}: {bad}")
        solids += [(node, piece, s, np.array(s.bounding_box())) for s in some]
    boxes = np.array([b for *_, b in solids])
    for i, j in combinations(range(len(solids)), 2):
        a, b = solids[i], solids[j]
        if a[0] == b[0] or (boxes[i, :3] > boxes[j, 3:]).any() or (boxes[j, :3] > boxes[i, 3:]).any():
            continue
        common = a[2] ^ b[2]
        volume = common.volume()
        if volume > VOLUME:
            thick = 2 * volume / common.surface_area()
            if thick > DEPTH:
                box = np.array(common.bounding_box())
                found.append((thick, volume, a[0], b[0], a[1], b[1], ((box[:3] + box[3:]) / 2).round(0)))
    return found, lost


def others():
    """The other groups' parts as solids in millimetres: those that stand still, and the front wheel and tyre on the driver's side."""
    from scipy.spatial.transform import Rotation
    still, wheel = [], []
    for path in ("body/taunus-coupe.glb", "engine/engine.glb", "accessories/accessories.glb", "systems/systems.glb"):
        if not (here.parent / path).exists():
            continue
        doc, values = read_glb(here.parent / path)
        for n in doc["nodes"]:
            if "mesh" not in n or n["name"].startswith("brake-hose-front"):                # the systems group drew these hoses too
                continue
            mesh = Mesh(np.zeros((0, 3)), np.zeros((0, 3), int))
            for q in doc["meshes"][n["mesh"]]["primitives"]:
                p = values(q["attributes"]["POSITION"]).astype(float) * n.get("scale", [1, 1, 1])
                p = (Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).apply(p) + n.get("translation", [0, 0, 0])) * 1000
                mesh = mesh + Mesh(p, values(q["indices"]).astype(int).reshape(-1, 3))
            low, high = mesh.points.min(0), mesh.points.max(0)
            if high[2] < 200 or low[1] > 1100 or n["name"].endswith("front-right"):
                continue
            (wheel if n["name"] in ("wheel-front-left", "tyre-front-left") else still).append((path.split("/")[0] + ":" + n["name"], "", mesh))
    return still, wheel


def cuts(items, sheets):
    """Where the surfaces of parts cut those of neighbours drawn as open sheets: (width of the cut, node, node, place)."""
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from draw import polydata
    found, still = {}, vtk.vtkMatrix4x4()
    sheets = [(node, mesh.points.min(0), mesh.points.max(0), polydata(mesh.points, mesh.faces)) for node, _, mesh in sheets]
    for node, _, mesh in items:
        low, high, own = mesh.points.min(0), mesh.points.max(0), None
        for other, a, b, data in sheets:
            if (a > high).any() or (b < low).any() or (node.startswith("front-wheel-studs") and "wheel-front" in other):        # the body's wheel has no holes for its studs
                continue
            own = own or polydata(mesh.points, mesh.faces)
            test = vtk.vtkCollisionDetectionFilter()
            for i, d in enumerate((own, data)):
                test.SetInputData(i, d)
                test.SetMatrix(i, still)
            test.SetCollisionModeToAllContacts()
            test.Update()
            if test.GetNumberOfContacts():
                p = vtk_to_numpy(test.GetContactsOutput().GetPoints().GetData())
                size = np.linalg.norm(np.ptp(p, axis=0))
                if size > found.get((node, other), (0,))[0]:
                    found[node, other] = size, ((p.min(0) + p.max(0)) / 2).round(0)
    return sorted(((size, a, b, at) for (a, b), (size, at) in found.items()), key=lambda q: -q[0])


def report(title, items):
    start = time.time()
    found, lost = touching(items)
    worst = {}                                               # of every pair, apart for metal on metal and for contacts with rubber in them
    for t, v, a, b, pa, pb, at in found:
        (a, pa), (b, pb) = sorted(((a, pa), (b, pb)))
        key = a, b, any(p == "boot" or p.endswith(":rubber") for p in (pa, pb))
        if key not in worst or v > worst[key][1]:
            worst[key] = (t, v, pa, pb, at)
    if "neighbours" in sys.argv:
        worst = {k: w for k, w in worst.items() if sum(":" in n for n in k[:2]) == 1}
        sheets = {n.split("/")[0] for n in lost}
        open_cuts = cuts([i for i in items if ":" not in i[0]], [i for i in items if i[0] in sheets])
        print(f"\n{title}: {len(worst)} overlaps with the other groups, {len(open_cuts)} cuts through their open sheets")
        for (a, b, _), (t, v, *_, at) in sorted(worst.items(), key=lambda q: -q[1][1]):
            print(f"  {t:5.2f} mm {v:9.0f} mm3  {a} x {b} at {at}")
        for size, a, b, at in open_cuts:
            print(f"  cut {size:3.0f} mm wide      {a} x {b} at {at}")
        return worst, {}
    soft = {k: w for k, w in worst.items() if k[2]}
    hard = {k: w for k, w in worst.items() if not k[2]}
    print(f"\n{title}: {len(hard)} pairs of metal parts overlap, {len(soft)} with rubber in them ({time.time() - start:.0f} s)" + (f"; skins not closed: {lost}" if lost else ""))
    for group, mark in ((hard, "metal "), (soft, "rubber")):
        for (a, b, _), (t, v, pa, pb, at) in sorted(group.items(), key=lambda q: -q[1][1]):
            print(f"  {mark} {t:5.2f} mm {v:9.0f} mm3  {a} [{pa}] x {b} [{pb}] at {at}")
    return hard, soft


def read_glb(path):
    raw = path.read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]

    def values(i):
        a, v = doc["accessors"][i], None
        v = doc["bufferViews"][a["bufferView"]]
        kind = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        width = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(blob, kind, a["count"] * width, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, width)
    return doc, values


def files():
    from scipy.spatial.transform import Rotation
    doc, values = read_glb(here / "front.glb")
    text = json.loads((here / "front.json").read_text())["parts"]
    names = [n["name"] for n in doc["nodes"]]
    assert len(set(names)) == len(names) and set(names) == set(text), set(names) ^ set(text)
    drawn = sum(doc["accessors"][p["indices"]]["count"] // 3 for n in doc["nodes"] for p in doc["meshes"][n["mesh"]]["primitives"])
    print(f"{len(names)} nodes, {drawn} triangles drawn, {len(doc['meshes'])} meshes, {len(doc['materials'])} plain materials")
    assert drawn < 200000
    for n in doc["nodes"]:
        if n["name"].startswith("front-hub-l") or n["name"].startswith("front-hub-r"):
            p = values(doc["meshes"][n["mesh"]]["primitives"][0]["attributes"]["POSITION"]).astype(float)
            p = Rotation.from_quat(n.get("rotation", [0, 0, 0, 1])).apply(p) + n.get("translation", [0, 0, 0])
            face = p[np.abs(np.hypot(p[:, 1] - M.HUB[1] / 1000, p[:, 2] - M.HUB[2] / 1000) - .075) < .0006]
            q = face[:, 1:]                                                       # a circle through the edge of its flange
            c = np.linalg.lstsq(np.column_stack([2 * q, np.ones(len(q))]), (q ** 2).sum(1), rcond=None)[0][:2]
            print(f"  {n['name']:18} middle of its flange y {c[0]:.4f} z {c[1]:.4f}; the wheel's: y {M.BODY.HUB_Y:.4f} z {M.BODY.WHEELBASE / 2:.4f}")
            assert np.allclose(c, [M.BODY.HUB_Y, M.BODY.WHEELBASE / 2], atol=1e-4)
    for name, row in text.items():
        assert row["exact"] in ("manual", "catalogue", "scan", "drawing", "estimated") and len(row["explode"]) == 3 and row["catalogue"] and row["source"], name


def poses():
    s = K.full_lock()
    up, down = M.TRAVEL_UP, -M.TRAVEL_DOWN
    return {"at rest": (0, 0), "full lock to the left": (0, s), "full lock to the right": (0, -s), "wheels up": (up, 0), "wheels down": (down, 0),
            "up, full lock to the left": (up, s), "up, full lock to the right": (up, -s), "down, full lock to the left": (down, s), "down, full lock to the right": (down, -s)}


if __name__ == "__main__":
    if (here / "front.glb").exists() and "rest" not in sys.argv:
        files()
    todo = poses()
    bad = 0
    for title, (rise, rack) in todo.items():
        if "rest" in sys.argv and title != "at rest":
            continue
        q = K.pose(rise, rack)
        if "neighbours" in sys.argv:
            still, wheel = others()
            mine = placed(rise, rack, both=title == "at rest")
            if title != "at rest":
                mine = [i for i in mine if MOVES.get(i[0].removesuffix("-left"), i[1]) not in ("", "fixed")] + [i for i in mine if i[1] == "fixed"]
            report(title, mine + still + [(n, "", m.moved(q["knuckle"])) for n, _, m in wheel])
            continue
        hard, _ = report(f"{title} (wheel {rise:+.0f} mm, rack {rack:+.0f} mm, left wheel turned {q['steer']:+.0f} degrees)", placed(rise, rack))
        bad += len(hard)
    sys.exit(bool(bad))
