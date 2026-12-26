"""Builds structure.glb and structure.json from measurements.py.

Usage, from the project folder: ~/.venvs/taunus-structure/bin/python cars/1983-gt-coupe/models/structure/build.py
It takes 3 seconds and 300 MB, so it needs no turn at tools/heavy.
The environment needs numpy, scipy and manifold3d; views.py and check.py also trimesh, embreex, Pillow and opencv.
floor.py, rails.py, bulkhead.py, nose.py and tail.py make the parts, sheet.py bends the metal.
"""
import json
import struct
import time
from pathlib import Path

import numpy as np

import bulkhead
import floor
import nose
import rails
import tail
from sheet import finish, lighter

HERE = Path(__file__).resolve().parent
BUDGET = 200_000
COLOURS = {                              # plain colours, close to what the photos show
    "painted steel": (.075, .078, .085), "steel": (.46, .47, .49), "aluminium": (.62, .63, .65), "zinc plated steel": (.60, .60, .56), "rubber": (.030, .030, .032), "tyre rubber": (.022, .022, .022), "fibreboard": (.115, .085, .060),
}
# So that neighbours can be told apart where they are welded together, their greys differ a little
SHADE = {"floor": 1.45, "body-rails": .80, "sills": 1.15, "bulkhead": 1.10, "wings-arches": 1.25, "floor-crossmember": 2.0, "cowl": 1.7}


def collect():
    parts = [p for group in (floor, rails, bulkhead, nose, tail) for p in group.parts()]
    names = [p.node for p in parts]
    assert len(set(names)) == len(names), "two parts share a name"
    for p in parts:
        assert p.exact in ("manual", "catalogue", "scan", "drawing", "estimated"), p.node
        assert p.material in COLOURS, f"{p.node}: no colour for {p.material}"
        p.shape = lighter(p.shape, .5)                                 # half the thickness of the sheet
        assert p.shape.status().name == "NoError" and p.shape.volume() > 0, p.node
    return parts


def write_glb(parts, path):
    """Writes the parts as named nodes in metres."""
    data, views, accessors, meshes, nodes, triangles = bytearray(), [], [], [], [], 0
    look = lambda p: (p.material, SHADE.get(p.id or p.node, 1.0) if p.material == "painted steel" else 1.0)
    materials = sorted({look(p) for p in parts})

    def store(array, kind, target):
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": array.nbytes, "target": target})
        entry = {"bufferView": len(views) - 1, "componentType": {np.dtype(np.float32): 5126, np.dtype(np.uint32): 5125, np.dtype(np.uint16): 5123}[array.dtype],
                 "count": len(array) if kind != "SCALAR" else array.size, "type": kind}
        if kind == "VEC3":
            entry["min"], entry["max"] = array.min(0).tolist(), array.max(0).tolist()
        accessors.append(entry)
        data.extend(array.tobytes())
        data.extend(b"\0" * (-len(data) % 4))
        return len(accessors) - 1

    for p in parts:
        vertices, normals, faces = finish(p.shape)
        index = faces.astype(np.uint16 if len(vertices) < 65536 else np.uint32).ravel()
        meshes.append({"name": p.node, "primitives": [{"attributes": {"POSITION": store((vertices / 1000).astype(np.float32), "VEC3", 34962), "NORMAL": store(normals.astype(np.float32), "VEC3", 34962)},
                                                       "indices": store(index, "SCALAR", 34963), "material": materials.index(look(p))}]})
        nodes.append({"name": p.node, "mesh": len(meshes) - 1})
        triangles += len(faces)
    scene = {"asset": {"version": "2.0", "generator": "models/structure/build.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "accessors": accessors,
             "bufferViews": views, "buffers": [{"byteLength": len(data)}],
             "materials": [{"name": m if k == 1 else f"{m} {k:.2f}", "pbrMetallicRoughness": {"baseColorFactor": [*(min(1, c * k) for c in COLOURS[m]), 1], "metallicFactor": 0, "roughnessFactor": .95}} for m, k in materials]}
    head = json.dumps(scene, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(data)))
        file.write(struct.pack("<I4s", len(head), b"JSON") + head)
        file.write(struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))
    return triangles


def describe(p):
    return {"name": p.name, "es": p.es, "id": p.id or p.node, "catalogue": [{"page": page, "fig": fig} for page, fig in p.catalogue], "material": p.material, "exact": p.exact, "source": p.source,
            "explode": [round(float(v), 3) for v in p.explode], "step": p.step}


if __name__ == "__main__":
    started = time.time()
    parts = collect()
    triangles = write_glb(parts, HERE / "structure.glb")
    (HERE / "structure.json").write_text(json.dumps({"parts": {p.node: describe(p) for p in parts}}, ensure_ascii=False, indent=1) + "\n")
    exact = {k: sum(p.exact == k for p in parts) for k in ("manual", "catalogue", "scan", "drawing", "estimated")}
    print(f"{len(parts)} parts, {triangles} triangles, {(HERE / 'structure.glb').stat().st_size / 1e6:.1f} MB, {time.time() - started:.0f} s; sizes from {exact}")
    if triangles > BUDGET:
        raise SystemExit(f"more than {BUDGET} triangles")
