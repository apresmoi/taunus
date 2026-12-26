"""Builds the engine from dimensions.json: engine.glb and engine.json, then tests it and draws pictures/.

Usage, from the project's folder: tools/heavy ~/.venvs/taunus-engine/bin/python models/engine/build_engine.py [--no-check] [--no-pictures]

It takes about four minutes and 2 GB of memory. The environment is made once with:
  uv venv --python 3.12 ~/.venvs/taunus-engine
  uv pip install --python ~/.venvs/taunus-engine/bin/python cadquery==2.5.2 scipy trimesh embreex rtree python-fcl pillow
"""
import json
import os
import re
import struct
import sys
import time

import numpy as np
from scipy.spatial.transform import Rotation

import motion
import parts
import top_end
from place_engine import place, stance
from sizes import HERE, S


def mesh_of(name):
    """Points in millimetres, triangles and normals of a shape."""
    shape = parts.SHAPES[name]
    if shape.build == "spring":
        points, faces, normals, _ = top_end.spring_mesh()
        return points - [0, top_end.spring_seat, 0], faces, normals
    corners, triangles = shape.build().tessellate(shape.chord, shape.turn)
    points, faces = np.array([c.toTuple() for c in corners]), np.array(triangles)
    p = points[faces]
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    faces = faces[size > 1e-9]
    # Every surface brings its own points, so averaging over the triangles round a point rounds curves and keeps corners.
    p = points[faces]
    flat = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flat /= np.linalg.norm(flat, axis=1, keepdims=True)
    normals = np.zeros_like(points)
    for i in range(3):
        a, b = p[:, (i + 1) % 3] - p[:, i], p[:, (i + 2) % 3] - p[:, i]
        angle = np.arccos(np.clip((a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1))
        np.add.at(normals, faces[:, i], flat * angle[:, None])
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    return points, faces, np.where(length > 1e-9, normals / np.maximum(length, 1e-9), [0, 1, 0])


def placed(part, angle, origin, axes):
    """Rotation, translation in metres and scale of a part in the car's frame."""
    turn, at, stretch = motion.placed(part, angle)
    return Rotation.from_matrix(axes) * turn, origin + axes @ at / 1000, stretch


def write_glb(path, meshes, origin, axes):
    """One mesh per shape and material, one node per part."""
    blob, views, accessors, gltf_meshes, materials, nodes, known, seen = bytearray(), [], [], [], [], [], {}, {}

    def store(array, target, kind, **more):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": array.nbytes, "target": target})
        blob.extend(array.tobytes())
        code = {"float32": 5126, "uint16": 5123, "uint32": 5125}[str(array.dtype)]
        accessors.append({"bufferView": len(views) - 1, "componentType": code, "count": len(array), "type": kind, **more})
        return len(accessors) - 1

    for part in parts.PARTS:
        look = (part.shape, part.material)
        if part.material not in seen:
            colour = (np.array(parts.COLOURS[part.material]) / 255) ** 2.2
            materials.append({"name": part.material, "doubleSided": False, "pbrMetallicRoughness": {"baseColorFactor": [*colour.round(4).tolist(), 1], "metallicFactor": 0, "roughnessFactor": 1}})
            seen[part.material] = len(materials) - 1
        if look not in known:
            points, faces, normals = meshes[part.shape]
            metres = (points / 1000).astype(np.float32)
            index = faces.astype(np.uint16 if len(points) < 65536 else np.uint32).ravel()
            gltf_meshes.append({"name": part.shape, "primitives": [{
                "attributes": {"POSITION": store(metres, 34962, "VEC3", min=metres.min(0).tolist(), max=metres.max(0).tolist()), "NORMAL": store(normals.astype(np.float32), 34962, "VEC3")},
                "indices": store(index, 34963, "SCALAR"), "material": seen[part.material]}]})
            known[look] = len(gltf_meshes) - 1
        turn, at, stretch = placed(part, 0, origin, axes)
        node = {"name": part.key, "mesh": known[look], "translation": at.round(7).tolist(), "rotation": turn.as_quat().round(8).tolist()}
        if not np.allclose(stretch, 1):
            node["scale"] = stretch.round(6).tolist()
        nodes.append(node)
    for i, view in enumerate(views):
        view["target"] = 34963 if accessors[i]["type"] == "SCALAR" else 34962
    document = {"asset": {"version": "2.0", "generator": "models/engine/build_engine.py"}, "scene": 0, "scenes": [{"name": "engine", "nodes": list(range(len(nodes)))}],
                "nodes": nodes, "meshes": gltf_meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob += b"\0" * (-len(blob) % 4)
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)


def describe(origin, axes, away):
    entries = {}
    for part in parts.PARTS:
        entries[part.key] = {
            "name": part.name, "es": part.es, "id": part.id, "catalogue": [{"page": page, "fig": fig} for page, fig in part.catalogue],
            "material": part.material, "exact": part.exact, "source": part.source,
            "explode": (axes @ np.array(part.apart, float) / 1000).round(4).tolist(), "step": part.step}
    gaps = np.array([g for gap in away.values() for g in gap if not np.isnan(g)])
    likely, doubt = S.engine.inside_forward
    fit = {"about": "how far the model is from the places measured in the photos, in millimetres: across the engine, up, along it",
           "inside": f"The photos show only the outside. Crankshaft, pistons and valves probably belong {likely:.0f} mm further forward, give or take {doubt:.0f}: engine.inside_forward in dimensions.json.",
           "stance": {"about": "degrees, and millimetres of the engine's origin in the car's frame; each with how far this fit may have it wrong, to which the error of the car's frame itself adds. "
                               "lean: of the cylinders towards the driver's side. turn: of the engine's front towards the driver's side.", **stance()},
           "rms": round(float(np.sqrt((gaps ** 2).mean())), 1), "points": {name: [None if np.isnan(g) else round(float(g), 1) for g in gap] for name, gap in away.items()}}
    return {"parts": entries, "motion": motion.numbers(parts.PARTS, origin, axes), "fit": fit}


def write_json(document):
    """Like json.dumps with indent=1, but with lists of numbers on one line."""
    text = json.dumps(document, ensure_ascii=False, indent=1)
    text = re.sub(r"\[\s+([-\d.eE,\s]+?)\s+\]", lambda found: "[" + re.sub(r"\s+", " ", found[1]) + "]", text)
    (HERE / "engine.json").write_text(text + "\n")


def main():
    started = time.time()
    origin, axes, away, _ = place()
    meshes = {}
    for name in parts.SHAPES:
        meshes[name] = mesh_of(name)
    drawn = sum(len(meshes[part.shape][1]) for part in parts.PARTS)
    print(f"{len(parts.PARTS)} parts from {len(meshes)} shapes, {drawn} triangles, {time.time() - started:.0f} s")
    if drawn >= 300_000:
        sys.exit("Too many triangles.")
    write_glb(HERE / "engine.glb", meshes, origin, axes)
    document = describe(origin, axes, away)
    if "--no-check" not in sys.argv:
        import check
        document["checks"] = check.run(meshes)
    write_json(document)
    if "--no-check" not in sys.argv:
        document["checks"]["motion_mjs_off_mm"] = off = check.javascript(meshes)
        print("motion.mjs is off by", off, "mm")
        write_json(document)
    print(f"Built in {time.time() - started:.0f} s", flush=True)
    if "--no-pictures" not in sys.argv:
        os.execv(sys.executable, [sys.executable, str(HERE / "pictures.py")])  # takes this process's place, which frees its memory


if __name__ == "__main__":
    main()
