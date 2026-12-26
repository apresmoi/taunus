"""Builds systems.glb and systems.json from measurements.py.

Usage, from the project folder: tools/heavy ~/.venvs/taunus-systems/bin/python cars/1983-gt-coupe/models/systems/build.py
The environment needs cadquery, numpy, scipy, shapely and trimesh.
"""
import json
import re
import struct
import time
from pathlib import Path

import numpy as np

import brakes
import cooling
import exhaust
import fuel
import heater
import pedals
import wipers
from shapes import finish

HERE = Path(__file__).resolve().parent
COLOURS = {                              # plain colours, close to what the photos show
    "painted steel": (.13, .13, .14), "blackened steel": (.20, .19, .20), "rusty steel": (.42, .27, .19), "steel": (.55, .56, .58), "spring steel": (.40, .41, .43),
    "zinc plated steel": (.66, .66, .62), "steel pipe": (.62, .55, .47), "cast iron": (.34, .35, .36), "aluminium": (.70, .71, .72), "brass": (.72, .58, .30),
    "painted brass": (.24, .23, .21), "rubber": (.10, .10, .11), "black plastic": (.16, .16, .18), "white plastic": (.86, .85, .79), "yellowed plastic": (.84, .74, .42),
    "gasket paper": (.62, .52, .38), "ceramic": (.80, .78, .72),
}


# The diagnosis guide's own names, so that a problem there lights these parts up: pattern of the node, id in cars/1983-gt-coupe/guide.
GUIDE = [
    ("exhaust-", "exhaust-system"), ("fuel-sender", "fuel-sender"), ("fuel-filter", "fuel-filter"), ("fuel-(supply|return|hose)", "fuel-hoses"), ("fuel-(tank$|cap|filler)", "fuel-tank"),
    ("brake-servo$", "brake-booster"), ("brake-(servo-check-valve|vacuum-hose)", "booster-vacuum-hose"), ("brake-master-cylinder", "master-cylinder"), ("brake-reservoir", "brake-fluid-reservoir"),
    ("brake-control-valve", "brake-valve"), ("brake-pipe-adapter", "brake-pipe-joint"), ("brake-pipe-", "brake-pipes"), ("brake-hose", "brake-hoses"), ("brake-light-switch", "brake-light-switch"),
    ("brake-pedal", "brake-pedal"), ("clutch-pedal", "clutch-pedal"), ("accelerator-(lever|cable)", "throttle-cable"), ("radiator$", "radiator"), ("radiator-cap", "radiator-cap"), ("fan-shroud", "fan-shroud"),
    ("radiator-hose-upper", "upper-radiator-hose"), ("radiator-hose-lower", "lower-radiator-hose"), ("thermostat", "thermostat"), ("overflow-", "coolant-overflow-tank"),
    ("heater-(hose|pipe)|choke-hose", "heater-hoses"), ("heater-core", "heater-core"), ("heater-case", "heater-box"), ("heater-blower-(plate|motor|wheel)", "heater-fan"), ("heater-blower-resistor", "heater-resistor"),
    ("heater-control", "heater-controls"), ("wiper-motor", "wiper-motor"), ("wiper-(link|pivot)", "wiper-linkage"), ("washer-tank", "washer-tank"), ("washer-pump", "washer-pump"), ("washer-(hose|jet)", "washer-hose"),
]


def guide_id(node):
    return next((name for pattern, name in GUIDE if re.match(pattern, node)), None)


def collect():
    parts = [p for group in (exhaust, fuel, brakes, pedals, cooling, heater, wipers) for p in group.parts()]
    names = [p.node for p in parts]
    assert len(set(names)) == len(names), "two parts share a name"
    for p in parts:
        assert p.exact in ("manual", "catalogue", "scan", "drawing", "estimated"), p.node
        assert p.material in COLOURS, f"{p.node}: no colour for {p.material}"
    return parts


def write_glb(parts, path):
    """Writes the parts as named nodes in metres. Equal parts point to one mesh."""
    data, views, accessors, meshes, nodes, triangles = bytearray(), [], [], [], [], 0
    materials = sorted({p.material for p in parts})
    known = {}

    def store(array, kind, target):
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": array.nbytes, "target": target})
        entry = {"bufferView": len(views) - 1, "componentType": {np.dtype(np.float32): 5126, np.dtype(np.uint32): 5125, np.dtype(np.uint16): 5123}[array.dtype],
                 "count": len(array) if kind != "SCALAR" else array.size, "type": kind}
        if target == 34962 and kind == "VEC3":
            entry["min"], entry["max"] = array.min(0).tolist(), array.max(0).tolist()
        accessors.append(entry)
        data.extend(array.tobytes())
        data.extend(b"\0" * (-len(data) % 4))
        return len(accessors) - 1

    for p in parts:
        key = p.shared or p.node
        if key not in known:
            vertices, normals, faces = finish(p.mesh)
            index = faces.astype(np.uint16 if len(vertices) < 65536 else np.uint32).ravel()
            meshes.append({"name": key, "primitives": [{"attributes": {"POSITION": store((vertices / 1000).astype(np.float32), "VEC3", 34962), "NORMAL": store(normals.astype(np.float32), "VEC3", 34962)},
                                                        "indices": store(index, "SCALAR", 34963), "material": materials.index(p.material)}]})
            known[key] = (len(meshes) - 1, len(faces))
        node = {"name": p.node, "mesh": known[key][0]}
        if p.place is not None:
            m = np.array(p.place, float)
            m[:3, 3] /= 1000
            node["matrix"] = m.T.ravel().tolist()
        nodes.append(node)
        triangles += known[key][1]
    scene = {"asset": {"version": "2.0", "generator": "models/systems/build.py"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "accessors": accessors,
             "bufferViews": views, "buffers": [{"byteLength": len(data)}],
             "materials": [{"name": m, "pbrMetallicRoughness": {"baseColorFactor": [*COLOURS[m], 1], "metallicFactor": 0, "roughnessFactor": .95}} for m in materials]}
    head = json.dumps(scene, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(data)))
        file.write(struct.pack("<I4s", len(head), b"JSON") + head)
        file.write(struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))
    return triangles


def describe(p):
    return {"name": p.name, "es": p.es, "id": guide_id(p.node) or p.id or p.node, "catalogue": [{"page": page, "fig": fig} for page, fig in p.catalogue], "material": p.material, "exact": p.exact, "source": p.source,
            "explode": [round(float(v), 3) for v in p.explode], "step": p.step}


if __name__ == "__main__":
    started = time.time()
    parts = collect()
    triangles = write_glb(parts, HERE / "systems.glb")
    (HERE / "systems.json").write_text(json.dumps({"parts": {p.node: describe(p) for p in parts}}, ensure_ascii=False, indent=1))
    exact = {k: sum(p.exact == k for p in parts) for k in ("manual", "catalogue", "scan", "drawing", "estimated")}
    print(f"{len(parts)} parts, {triangles} triangles, {(HERE / 'systems.glb').stat().st_size / 1e6:.1f} MB, {time.time() - started:.0f} s; sizes from {exact}")
    from fuel import tank
    print(f"the fuel tank holds {tank().volume / 1e6:.1f} litres")
