"""Put the 3D models of the car's parts on the website.

Usage: python tools/models.py [--without group,group] [models-folder] [target-folder]

Collects the groups described in models/FORMAT.md into web/public/models/: the .glb files, and
models.json with what is known about the parts. Where tools/paint has laid the owner's photos over a
group, it takes that version and its picture. Reports parts without a node, nodes without a
description and groups that are not there yet.
"""
import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project / "models/body"))
from measurements import HUB_Y, WHEELBASE  # noqa: E402

parser = argparse.ArgumentParser(description="Put the 3D models of the car's parts on the website.")
parser.add_argument("--without", default="", help="groups to leave out, such as unfinished ones: front,systems")
parser.add_argument("source", nargs="?", type=Path, default=project / "models")
parser.add_argument("target", nargs="?", type=Path, default=project / "web/public/models")
arguments = parser.parse_args()
source, target, unfinished = arguments.source, arguments.target, arguments.without.split(",")
GROUPS = {
    "body": "Body",
    "engine": "Engine",
    "accessories": "Ignition, charging, carburettor, A/C",
    "drivetrain": "Gearbox and rear axle",
    "front": "Front axle and steering",
    "systems": "Exhaust, fuel, brakes, cooling",
    "inside": "Cabin, doors, switches",
    "wiring": "Wiring",
    "structure": "Floor and frame",
}
# Simple versions of what another group has in full: they are for looking at their own group alone.
STAND_INS = {"engine": ("accessories", ["crankshaft-pulley", "pulley-bolt", "distributor", "oil-filter"]), "body": ("structure", ["boot-well"])}


def read_glb(path):
    """The scene description of a .glb file, and its number of triangles."""
    with open(path, "rb") as file:
        file.seek(12)
        length, _ = struct.unpack("<II", file.read(8))
        scene = json.loads(file.read(length))
    triangles = [
        sum(scene["accessors"][p["indices"]]["count"] // 3 for p in mesh["primitives"] if "indices" in p)
        for mesh in scene.get("meshes", [])
    ]
    return scene, sum(triangles[node["mesh"]] for node in scene["nodes"] if "mesh" in node)


def painted(group, model):
    """What tools/paint has made of a group, if it did so with this very model."""
    description = source / "painted" / f"{group}.json"
    if not description.exists():
        return None
    paint = json.loads(description.read_text())
    if paint["source"] != hashlib.sha256(model.read_bytes()).hexdigest():
        print(f"{group}: changed since the photos were painted on it, so it stays plain until tools/paint has run again")
        return None
    return paint


def with_wheels(motions):
    """How everything behind the engine turns, and the road wheels with it: the front ones roll along."""
    motions["axes"]["front-wheels"] = {"point": [0, HUB_Y, WHEELBASE / 2], "direction": motions["axes"]["rear-axle"]["direction"]}
    for end, axis in (("front", "front-wheels"), ("rear", "rear-axle")):
        for side in ("left", "right"):
            for part in ("wheel", "tyre"):
                motions["turns"][f"{part}-{end}-{side}"] = {**motions["turns"][f"half-shaft-{side}"], "axis": axis}
    return motions


target.mkdir(parents=True, exist_ok=True)
found = {"groups": [], "parts": []}
for group, title in GROUPS.items():
    models = sorted((source / group).glob("*.glb"))
    description = source / group / f"{group}.json"
    if not models or not description.exists() or group in unfinished:
        print(f"{group}: not there yet")
        continue
    scene, triangles = read_glb(models[0])
    names = {node.get("name") for node in scene["nodes"]}
    described = json.loads(description.read_text())
    parts = described["parts"]
    if group == "engine":
        found["motion"] = described.get("motion")  # how it runs, for models/engine/motion.mjs
    if group == "drivetrain":
        found["drive"] = with_wheels(described["motions"])  # how it turns in each gear, for web/src/drive.ts
    for name in parts.keys() - names:
        print(f"{group}: no node for {name}")
    for node in scene["nodes"]:
        if "mesh" in node and node.get("name") not in parts:
            print(f"{group}: {node.get('name')} has no description")
    entry, colours = {"id": group, "title": title}, {}
    if paint := painted(group, models[0]):
        models = [source / "painted" / f"{group}.glb"]
        entry["paint"] = f"{group}.webp"
        shutil.copy(source / "painted" / entry["paint"], target)
        colours = {name: {"color": part["color"]} for name, part in paint["parts"].items() if part.get("color")}
    shutil.copy(models[0], target / f"{group}.glb")
    found["groups"].append({**entry, "bytes": models[0].stat().st_size})
    found["parts"] += [{"node": name, "group": group, **part, **colours.get(name, {})} for name, part in parts.items() if name in names]
    print(f"{group}: {len(parts)} parts, {triangles} triangles, {models[0].stat().st_size / 1e6:.1f} MB")
for part in found["parts"]:
    other, nodes = STAND_INS.get(part["group"], ("", []))
    if part["node"] in nodes and any(group["id"] == other for group in found["groups"]):
        part["standIn"] = True
(target / "models.json").write_text(json.dumps(found, ensure_ascii=False))

# What the guide cannot light up, by the rule of isSame in web/src/car.ts
known = {part["id"] for part in found["parts"]}
drawn = {(place["page"], place["fig"]) for part in found["parts"] for place in part.get("catalogue") or []}
unseen = [
    part["id"] for name in ("engine", "chassis", "body") for part in json.loads((project / f"docs/guide/{name}.json").read_text())["parts"]
    if not ({part["id"], *part.get("model", [])} & known or {(place["page"], place["fig"]) for place in part.get("catalogue", [])} & drawn)
]
print(f"{len(unseen)} parts of the guide have no model: {', '.join(unseen)}")
