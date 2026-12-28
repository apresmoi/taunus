"""Builds the inside of the car from measurements.py: inside.glb and inside.json.

Usage: ../../../../tools/heavy ~/.venvs/taunus-accessories/bin/python build.py [--only word,word]

Needs manifold3d, vtk, numpy, scipy and fast-simplification (Python 3.12):
  uv venv --python 3.12 ~/.venvs/taunus-accessories
  uv pip install --python ~/.venvs/taunus-accessories/bin/python manifold3d vtk scipy fast-simplification trimesh embreex pillow opencv-python-headless
views.py draws the pictures, check.py looks for parts that run through others.
"""
import importlib
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

import measurements as M
from apart import way_of
from shapes import merge

HERE = Path(__file__).resolve().parent
MODULES = ("dashboard", "instruments", "column", "electrics", "aircon", "console", "mats", "roof", "seats", "belts", "doors", "boot")
MOST = 420_000                                                  # triangles, most of them in the seams of the seats
COLOURS = {   # one plain colour per material, as seen in the photos; black things light enough to show their shape
    "black vinyl": (58, 59, 63), "black plastic": (46, 47, 51), "black painted steel": (66, 69, 76), "black rubber": (38, 38, 41), "black board": (74, 73, 72), "black webbing": (52, 50, 54), "brown webbing": (104, 84, 70),
    "black leather": (50, 50, 54), "black carpet": (36, 38, 42), "black cloth": (62, 62, 64), "dark grey plastic": (88, 90, 94), "grey plastic": (146, 146, 142), "grey metal": (150, 151, 148),
    "wood trim": (104, 58, 46), "varnished wood": (186, 116, 44), "chromed metal": (198, 200, 204), "steel": (160, 163, 168), "zinc-plated steel": (184, 180, 158), "aluminium": (202, 205, 208),
    "copper": (184, 115, 68), "brass": (196, 160, 82), "white plastic": (222, 220, 212), "cream plastic": (206, 196, 160), "white print": (232, 232, 228), "orange plastic": (240, 134, 38), "red plastic": (196, 36, 40), "red thread": (208, 44, 48),
    "dark red plastic": (116, 32, 40), "green plastic": (54, 130, 92), "blue plastic": (52, 96, 176), "clear plastic": (206, 214, 216), "mirror glass": (178, 192, 198), "circuit board": (156, 96, 52), "foam": (120, 112, 96),
}
SEE_THROUGH = {"clear plastic": .28}


def all_parts(words=()):
    out = []
    for name in MODULES:
        if not (HERE / f"{name}.py").exists():
            continue
        started = time.time()
        found = list(importlib.import_module(name).parts())
        print(f"{name:12} {len(found):3} parts {time.time() - started:6.1f} s", flush=True)
        out += found
    return [p for p in out if not words or any(w in p.key for w in words)]


def meshes_of(parts):
    """The meshes of every part by their materials; those that the car has several times are made once."""
    def made(shape, p):
        return {m: merge(s, crease=p.crease) for m, s in (shape if isinstance(shape, dict) else {p.material: shape}).items()}
    known, out = {}, {}
    for p in parts:
        if callable(p.shape):
            if (p.shape, p.material) not in known:
                known[p.shape, p.material] = made(p.shape(), p)
            out[p.key] = known[p.shape, p.material]
        else:
            out[p.key] = made(p.shape, p)
    return out


def write_glb(path, parts, meshes):
    """One node per part, in metres; equal parts share a mesh. Parts of a door carry its hinge, as the bodywork's nodes do."""
    blob, views, accessors, gltf_meshes, materials, nodes, known, seen = bytearray(), [], [], [], [], [], {}, {}

    def store(array, target, kind, **more):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes, "target": target})
        blob.extend(array.tobytes())
        accessors.append({"bufferView": len(views) - 1, "componentType": {"float32": 5126, "uint16": 5123, "uint32": 5125}[str(array.dtype)], "count": len(array), "type": kind, **more})
        return len(accessors) - 1

    def number(material):
        if material not in seen:
            plain = material.split(" @")[0]
            colour = (np.array(COLOURS[plain]) / 255) ** 2.2
            clear = SEE_THROUGH.get(plain, 1)
            materials.append({"name": material, "pbrMetallicRoughness": {"baseColorFactor": [*colour.round(4).tolist(), clear], "metallicFactor": 0, "roughnessFactor": 1}, **({"alphaMode": "BLEND"} if clear < 1 else {})})
            seen[material] = len(materials) - 1
        return seen[material]

    for p in parts:
        look = id(meshes[p.key])
        if look not in known:
            pieces = []
            for material, mesh in meshes[p.key].items():
                points = (mesh.points / 1000).astype(np.float32)
                index = mesh.faces.astype(np.uint16 if len(points) < 65536 else np.uint32).ravel()
                pieces.append({"attributes": {
                    "POSITION": store(points, 34962, "VEC3", min=points.min(0).tolist(), max=points.max(0).tolist()), "NORMAL": store(mesh.normals.astype(np.float32), 34962, "VEC3")},
                    "indices": store(index, 34963, "SCALAR"), "material": number(material)})
            gltf_meshes.append({"name": p.id or p.key, "primitives": pieces})
            known[look] = len(gltf_meshes) - 1
        node = {"name": p.key, "mesh": known[look]}
        if p.place is not None:
            node |= {"translation": (p.place.origin / 1000).round(7).tolist(), "rotation": Rotation.from_matrix(p.place.axes).as_quat().round(8).tolist()}
        if p.door:
            node["extras"] = {"hinge": M.DOOR_HINGES[p.door]}
        nodes.append(node)
    document = {"asset": {"version": "2.0", "generator": "models/inside/build.py"}, "scene": 0, "scenes": [{"name": "inside", "nodes": list(range(len(nodes)))}],
                "nodes": nodes, "meshes": gltf_meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob) + -len(blob) % 4}]}
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)


def describe(parts):
    return {"parts": {p.key: {**({"moves": p.moves} if p.moves else {}), "name": p.name, "es": p.es, "id": p.id or p.key, "catalogue": [{"page": page, "fig": fig} for page, fig in p.catalogue], "material": p.material,
                              "exact": p.exact, "source": p.source, "explode": list(way_of(p.key)[0]), "step": way_of(p.key)[1]} for p in parts}}


def main():
    started = time.time()
    words = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ()
    parts = all_parts(words)
    names = [p.key for p in parts]
    twice = {n for n in names if names.count(n) > 1}
    if twice:
        sys.exit(f"Two parts share a name: {twice}")
    meshes = meshes_of(parts)
    count = {p.key: sum(len(mesh.faces) for mesh in meshes[p.key].values()) for p in parts}
    total = sum(count.values())
    if words:
        for p in parts:
            print(f"{p.key:32} {count[p.key]:6} triangles")
        return
    write_glb(HERE / "inside.glb", parts, meshes)
    (HERE / "inside.json").write_text(json.dumps(describe(parts), ensure_ascii=False, indent=1))
    print(f"{len(parts)} parts, {total} triangles, {(HERE / 'inside.glb').stat().st_size / 1e6:.1f} MB, {time.time() - started:.0f} s")
    if total >= MOST:
        sys.exit("Too many triangles.")


if __name__ == "__main__":
    main()
