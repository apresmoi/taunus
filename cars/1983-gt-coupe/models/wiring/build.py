"""Builds wiring.glb and wiring.json from measurements.py.

Usage, from the project folder: tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/wiring/build.py
Needs numpy, scipy and trimesh. Takes a few seconds.
"""
import json
import struct
from pathlib import Path

import numpy as np

import measurements as M
import shapes

HERE = Path(__file__).resolve().parent


def slack(radius, exact):
    """Millimetres by which a smooth line may miss its measured points. Thin wires turn in tighter loops."""
    return min(2.0, radius / 2) if exact == "scan" else 0


def run(kind, radius, points, exact):
    """One sleeve, tube, cable, wire or braid."""
    if kind == "braid":
        return shapes.strap(shapes.curve(points, 0, 8), 2 * radius, 3.5, (.94, .1, .34))
    path = shapes.curve(points, slack(radius, exact), 14 if radius < 3 else 10)
    return shapes.corrugated(path, radius) if kind.endswith("-tube") else shapes.tube(path, radius)


def extra(what, *where):
    """A plug, eyelet, grommet or cable tie, and what it is made of."""
    if what == "plug":
        *where, kind = where
        return kind, shapes.plug(*where)
    return {"eyelet": "metal", "grommet": "rubber", "tie": "tie"}[what], getattr(shapes, what)(*where)


def collect():
    """For every loom its surfaces, by material."""
    out = {}
    for entry in M.LOOMS:
        pieces = {}
        for kind, radius, points in entry["runs"]:
            pieces.setdefault(kind, []).append(run(kind, radius, points, entry["exact"]))
        for made in entry["extras"]:
            kind, mesh = extra(*made)
            pieces.setdefault(kind, []).append(mesh)
        assert entry["node"] not in out, entry["node"]
        out[entry["node"]] = {kind: shapes.join(*meshes) for kind, meshes in pieces.items()}
    return out


def linear(colour):
    c = np.asarray(colour)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).round(4).tolist()


def write_glb(looms, path):
    """Named nodes in metres. A loom whose wires show has one surface for each colour."""
    data, views, accessors, meshes, triangles = bytearray(), [], [], [], 0
    kinds = sorted({kind for pieces in looms.values() for kind in pieces})

    def store(array, shape, target):
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": array.nbytes, "target": target})
        entry = {"bufferView": len(views) - 1, "componentType": {"f": 5126, "u": 5123 if array.dtype == np.uint16 else 5125}[array.dtype.kind], "count": len(array), "type": shape}
        if shape == "VEC3":
            entry["min"], entry["max"] = array.min(0).tolist(), array.max(0).tolist()
        accessors.append(entry)
        data.extend(array.tobytes())
        data.extend(b"\0" * (-len(data) % 4))
        return len(accessors) - 1

    for node, pieces in looms.items():
        surfaces = []
        for kind, mesh in pieces.items():
            vertices, normals, faces = shapes.finish(mesh)
            index = faces.astype(np.uint16 if len(vertices) < 65536 else np.uint32).ravel()
            surfaces.append({"attributes": {"POSITION": store((vertices / 1000).astype(np.float32), "VEC3", 34962), "NORMAL": store(normals.astype(np.float32), "VEC3", 34962)},
                             "indices": store(index, "SCALAR", 34963), "material": kinds.index(kind)})
            triangles += len(faces)
        meshes.append({"name": node, "primitives": surfaces})
    scene = {"asset": {"version": "2.0", "generator": "models/wiring/build.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(meshes)))}], "nodes": [{"name": m["name"], "mesh": i} for i, m in enumerate(meshes)],
             "meshes": meshes, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}],
             "materials": [{"name": M.KINDS[k][0], "pbrMetallicRoughness": {"baseColorFactor": [*linear(M.KINDS[k][1]), 1], "metallicFactor": 0, "roughnessFactor": 1}} for k in kinds]}
    head = json.dumps(scene, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(data)))
        file.write(struct.pack("<I4s", len(head), b"JSON") + head)
        file.write(struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))
    return triangles


def describe(entry):
    main = (entry["runs"] or [("plug",)])[0][0]
    return {"name": entry["name"], "es": entry["es"], "id": entry["id"], "catalogue": [{"page": page, "fig": fig} for page, fig in entry["catalogue"]], "material": M.KINDS[main][0],
            "exact": entry["exact"], "source": entry["source"], "explode": list(entry["explode"]), "step": entry["step"]}


if __name__ == "__main__":
    looms = collect()
    triangles = write_glb(looms, HERE / "wiring.glb")
    (HERE / "wiring.json").write_text(json.dumps({"parts": {entry["node"]: describe(entry) for entry in M.LOOMS}}, ensure_ascii=False, indent=1))
    exact = {k: sum(entry["exact"] == k for entry in M.LOOMS) for k in ("scan", "drawing", "estimated")}
    print(f"{len(looms)} looms, {triangles} triangles, {(HERE / 'wiring.glb').stat().st_size / 1e6:.1f} MB; places from {exact}")
