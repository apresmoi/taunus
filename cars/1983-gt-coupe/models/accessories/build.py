"""Builds the engine's accessories from measurements.py: accessories.glb and accessories.json.

Usage: ../../../../tools/heavy ~/.venvs/taunus-accessories/bin/python build.py [--only word,word]

Needs CadQuery, numpy, scipy and trimesh with fast-simplification (Python 3.12):
  uv venv --python 3.12 ~/.venvs/taunus-accessories
  uv pip install --python ~/.venvs/taunus-accessories/bin/python cadquery scipy trimesh fast-simplification embreex pillow
views.py draws the pictures, check.py compares the model with the photos and the engine.
"""
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np

import measurements as M
from part import GUIDE_ID
from shapes import Mesh, flat, merge

HERE = Path(__file__).resolve().parent
COLOURS = {   # one plain colour per material, as seen
    "painted steel tube": (110, 102, 122), "steel": (172, 176, 181), "zinc-plated steel": (190, 186, 160), "dark steel": (92, 95, 100), "cast iron": (108, 116, 126),
    "gasket": (60, 60, 64), "cast aluminium": (186, 188, 190), "aluminium": (205, 208, 212), "rough aluminium": (150, 147, 140), "zinc casting": (168, 172, 178),
    "blue painted steel": (38, 98, 176), "black painted steel": (44, 46, 52), "green-grey painted steel": (112, 122, 108), "paper": (214, 196, 150), "rubber": (48, 48, 52),
    "belt rubber": (30, 30, 34), "orange silicone": (238, 104, 40), "black plastic": (38, 40, 45), "red plastic": (206, 36, 36), "clear plastic": (196, 204, 206),
    "copper": (184, 115, 68), "brass": (196, 160, 82), "bronze": (156, 122, 78), "white painted steel": (218, 212, 198), "battery case": (62, 64, 68), "ceramic": (228, 225, 215),
    "brown plastic": (110, 62, 40), "dark red plastic": (92, 36, 36), "green plastic": (92, 158, 92),
}


def normals_of(points, faces, crease=None):
    """Averages the triangles round each point, weighted by their angle."""
    p = points[faces]
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    if crease is not None:   # split the points where the surface turns sharply
        import trimesh
        mesh = trimesh.graph.smooth_shade(trimesh.Trimesh(points, faces, process=True), angle=np.radians(crease))
        return normals_of(np.asarray(mesh.vertices), np.asarray(mesh.faces))
    total = np.zeros_like(points)
    for i in range(3):
        a, b = p[:, (i + 1) % 3] - p[:, i], p[:, (i + 2) % 3] - p[:, i]
        angle = np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12), -1, 1))
        np.add.at(total, faces[:, i], normal * angle[:, None])
    return Mesh(points, faces, total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-12))


def mesh_of(shape, chord, turn):
    if isinstance(shape, Mesh):
        return shape
    corners, triangles = shape.tessellate(chord, turn)
    points, faces = np.array([c.toTuple() for c in corners]), np.array(triangles)
    p = points[faces]
    faces = faces[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-9]
    return normals_of(points, faces)


def all_parts():
    import air_fuel, aircon, belts, charging, electrics, exhaust, fluids, ignition
    return [p for module in (air_fuel, ignition, charging, belts, aircon, fluids, exhaust, electrics) for p in module.PARTS]


def frame(part):
    """Turns points of a part's frame into the car's, in metres: matrix and shift."""
    turn, shift = (M.AXES.T, M.ORIGIN) if part.frame == "engine" else (np.eye(3), np.zeros(3))
    if part.place:
        at, z, x = (np.array(v, float) for v in part.place)
        z /= np.linalg.norm(z)
        x -= (x @ z) * z
        x /= np.linalg.norm(x)
        local = np.stack([x, np.cross(z, x), z], 1)
        turn, shift = turn @ local, turn @ at + shift
    return turn, shift / 1000


def make(parts, log=True):
    """Meshes in millimetres: those of single parts already in the car's frame, those used several times in their own."""
    meshes, known = {}, {}
    for part in parts:
        started = time.time()
        if part.place and part.build in known:
            meshes[part.key] = known[part.build]
            continue
        mesh = merge([mesh_of(s, part.chord, part.turn) for s in flat([part.build()])])
        if part.place:
            known[part.build] = mesh
        else:
            turn, shift = frame(part)
            mesh = mesh.moved(turn, shift * 1000)
        meshes[part.key] = mesh
        if log:
            print(f"{part.key:30} {len(mesh.faces):6} triangles {time.time() - started:5.1f} s", flush=True)
    return meshes


def write_glb(path, parts, meshes):
    """One node per part; equal parts share one mesh."""
    blob, views, accessors, gltf_meshes, materials, nodes, known, seen = bytearray(), [], [], [], [], [], {}, {}

    def store(array, target, kind, **more):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes, "target": target})
        blob.extend(array.tobytes())
        accessors.append({"bufferView": len(views) - 1, "componentType": {"float32": 5126, "uint16": 5123, "uint32": 5125}[str(array.dtype)], "count": len(array), "type": kind, **more})
        return len(accessors) - 1

    for part in parts:
        mesh = meshes[part.key]
        if part.material not in seen:
            colour = (np.array(COLOURS[part.material]) / 255) ** 2.2
            materials.append({"name": part.material, "pbrMetallicRoughness": {"baseColorFactor": [*colour.round(4).tolist(), 1], "metallicFactor": 0, "roughnessFactor": 1}})
            seen[part.material] = len(materials) - 1
        look = (id(mesh), part.material)
        if look not in known:
            points = (mesh.points / 1000).astype(np.float32)
            index = mesh.faces.astype(np.uint16 if len(points) < 65536 else np.uint32).ravel()
            gltf_meshes.append({"name": part.id or part.key, "primitives": [{"attributes": {
                "POSITION": store(points, 34962, "VEC3", min=points.min(0).tolist(), max=points.max(0).tolist()), "NORMAL": store(mesh.normals.astype(np.float32), 34962, "VEC3")},
                "indices": store(index, 34963, "SCALAR"), "material": seen[part.material]}]})
            known[look] = len(gltf_meshes) - 1
        node = {"name": part.key, "mesh": known[look]}
        if part.place:
            from scipy.spatial.transform import Rotation
            turn, shift = frame(part)
            node |= {"translation": shift.round(7).tolist(), "rotation": Rotation.from_matrix(turn).as_quat().round(8).tolist()}
        nodes.append(node)
    document = {"asset": {"version": "2.0", "generator": "models/accessories/build.py"}, "scene": 0, "scenes": [{"name": "accessories", "nodes": list(range(len(nodes)))}],
                "nodes": nodes, "meshes": gltf_meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob) + -len(blob) % 4}]}
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)


def describe(parts):
    return {"parts": {p.key: {"name": p.name, "es": p.es, "id": GUIDE_ID.get(p.key) or p.id or p.key, "catalogue": [{"page": page, "fig": fig} for page, fig in p.catalogue], "material": p.material,
                              "exact": p.exact, "source": p.source, "explode": (np.array(p.apart, float) / 1000).round(3).tolist(), "step": p.step} for p in parts}}


def main():
    started = time.time()
    parts = all_parts()
    if "--only" in sys.argv:                                     # a quick test: builds some parts and writes nothing
        words = sys.argv[sys.argv.index("--only") + 1].split(",")
        make([p for p in parts if any(w in p.key for w in words)])
        return
    names = [p.key for p in parts]
    assert len(set(names)) == len(names), "two parts share a name"
    assert not set(GUIDE_ID) - set(names), "part.py names nodes that do not exist"
    meshes = make(parts)
    total = sum(len(meshes[p.key].faces) for p in parts)
    write_glb(HERE / "accessories.glb", parts, meshes)
    (HERE / "accessories.json").write_text(json.dumps(describe(parts), ensure_ascii=False, indent=1))
    print(f"{len(parts)} parts, {total} triangles, {(HERE / 'accessories.glb').stat().st_size / 1e6:.1f} MB, {time.time() - started:.0f} s")
    if total >= 300_000:
        sys.exit("Too many triangles.")


if __name__ == "__main__":
    main()
