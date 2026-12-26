"""Builds the front end: front.glb and front.json from measurements.py.

Usage, from the project's folder: tools/heavy ~/.venvs/taunus-front/bin/python cars/1983-gt-coupe/models/front/build_front.py [part ...]

Needs Python 3.12 with cadquery, numpy, scipy, vtk, fast-simplification (and manifold3d, opencv-python-headless and pillow for
check.py and pictures.py). Naming parts rebuilds only those and takes the others from the last build.
"""
import hashlib
import importlib
import json
import pickle
import struct
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import measurements as M  # noqa: E402
from parts import MATERIALS, PARTS  # noqa: E402
from shapes import Mesh, mirrored  # noqa: E402

CACHE = here / "build"
SIDES = (("left", "left", "izquierdo", "izquierda"), ("right", "right", "derecho", "derecha"))
FEMININE = {"Rótula", "Barra", "Bieleta", "Maza", "Punta", "Tuerca", "Pastillas"}
PLURAL = {"Bulones", "Pistones", "Pastillas"}


def pieces(name, fresh=False):
    """The meshes of one part on the driver's side (or in the middle): what each moves with, and its mesh."""
    spec, out = PARTS[name], []
    store = CACHE / f"{name}.pickle"
    if store.exists() and not fresh:
        return [(m, Mesh(p, f)) for m, p, f in pickle.loads(store.read_bytes())]
    for path in spec["build"]:
        module, function = path.split(".")
        made = getattr(importlib.import_module(module), function)()
        for move, mesh in (made.items() if isinstance(made, dict) else [("", made)]):
            out.append((move, mesh.welded()))
    CACHE.mkdir(exist_ok=True)
    store.write_bytes(pickle.dumps([(m, x.points, x.faces) for m, x in out]))
    return out


def other_side(plane):
    """The turn that puts a part, symmetrical about a plane, on the other side of the car."""
    p, n = (np.array(v, float) for v in plane)
    flip = np.eye(4)
    flip[:3, :3] -= 2 * np.outer(n, n)
    flip[:3, 3] = 2 * n * (p @ n)
    return np.diag([-1., 1, 1, 1]) @ flip


def nodes(fresh=()):
    """Every node of the model: name, part, mesh in mm, matrix, and the node whose mesh it shares."""
    out = []
    for name, spec in PARTS.items():
        start = time.time()
        mesh = Mesh(np.zeros((0, 3)), np.zeros((0, 3), int))
        for _, m in pieces(name, name in fresh):
            mesh = mesh + m
        if name in fresh:
            print(f"{name:32} {len(mesh.faces):6} triangles {time.time() - start:6.1f} s", flush=True)
        if spec["sides"] == "one":
            out.append((name, name, mesh, np.eye(4), None))
        else:
            out.append((f"{name}-left", name, mesh, np.eye(4), None))
            if spec["twin"]:
                out.append((f"{name}-right", name, mesh, other_side(spec["twin"]), f"{name}-left"))
            else:
                out.append((f"{name}-right", name, mirrored(mesh), np.eye(4), None))
    return out


def spanish(text, side):
    """Adds the side, agreeing with the noun."""
    first = text.split()[0]
    word = side[3] if first in FEMININE else side[2]
    return f"{text}, {'lado ' + side[2] if first in PLURAL else word}"


def describe():
    parts = {}
    for name, spec in PARTS.items():
        for side in (SIDES if spec["sides"] == "pair" else (None,)):
            explode = [float(v) for v in spec["explode"]]
            if side and side[0] == "right":
                explode[0] = -explode[0]
            parts[f"{name}-{side[0]}" if side else name] = {
                "name": f"{spec['name']}, {side[1]}" if side else spec["name"], "es": spanish(spec["es"], side) if side else spec["es"], "id": spec["id"] or name,
                "catalogue": spec["catalogue"], "material": spec["material"], "exact": spec["exact"], "source": spec["source"], "explode": explode, "step": spec["step"]}
    return {"parts": parts}


def write_glb(items, path):
    """One node per part, one plain material per kind of surface; equal parts share a mesh."""
    data, views, accessors, meshes, out_nodes = bytearray(), [], [], [], []
    names = list(MATERIALS)

    def store(array, target, **more):
        while len(data) % 4:
            data.append(0)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": array.nbytes, "target": target})
        data.extend(array.tobytes())
        accessors.append({"bufferView": len(views) - 1, **more})
        return len(accessors) - 1

    index = {}
    for name, kind, mesh, matrix, like in items:
        if like is None:
            points, normals, faces = mesh.shaded()
            points = (points / 1000).astype(np.float32)
            small = len(points) < 65536
            faces = faces.astype(np.uint16 if small else np.uint32).ravel()
            primitive = {"attributes": {
                "POSITION": store(points, 34962, componentType=5126, count=len(points), type="VEC3", min=points.min(0).tolist(), max=points.max(0).tolist()),
                "NORMAL": store(normals.astype(np.float32), 34962, componentType=5126, count=len(points), type="VEC3")},
                "indices": store(faces, 34963, componentType=5123 if small else 5125, count=len(faces), type="SCALAR"), "material": names.index(PARTS[kind]["material"])}
            meshes.append({"name": name.removesuffix("-left") if PARTS[kind]["twin"] else name, "primitives": [primitive]})
            index[name] = len(meshes) - 1
        node = {"name": name, "mesh": index[like or name]}
        if like:
            node["rotation"] = [round(float(v), 9) for v in Rotation.from_matrix(matrix[:3, :3]).as_quat()]
            node["translation"] = [round(float(v), 7) for v in matrix[:3, 3] / 1000]
        out_nodes.append(node)
    materials = [{"name": n, "pbrMetallicRoughness": {"baseColorFactor": [*c, 1.], "metallicFactor": 0., "roughnessFactor": 1.}} for n, c in MATERIALS.items()]
    while len(data) % 4:
        data.append(0)
    head = json.dumps({"asset": {"version": "2.0", "generator": "models/front/build_front.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(out_nodes)))}], "nodes": out_nodes, "meshes": meshes,
                       "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(data)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))


def main(names):
    start = time.time()
    unknown = [n for n in names if n not in PARTS]
    if unknown:
        sys.exit(f"no such part: {', '.join(unknown)}")
    items = nodes(set(names) or set(PARTS))
    write_glb(items, here / "front.glb")
    (here / "front.json").write_text(json.dumps(describe(), indent=1, ensure_ascii=False) + "\n")
    drawn = sum(len(i[2].faces) for i in items)
    print(f"{len(items)} nodes, {drawn} triangles drawn, {sum(len(i[2].faces) for i in items if i[4] is None)} stored, {(here / 'front.glb').stat().st_size / 1e6:.1f} MB, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
