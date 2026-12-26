"""Put the 3D models of the car's parts on the website.

Usage: python tools/models.py [--without group,group] [models-folder] [target-folder]

Collects the groups described in models/FORMAT.md into models/ of the car's files for the website: the
.glb files, and models.json with what is known about the parts. On the owner's computer private/models/
gets a list of its own, which stays out of the public repository: it also has the parts in models/own,
and the groups on which tools/paint has laid the owner's photos, with their pictures. Reports parts without
a node, nodes without a description and groups that are not there yet.
"""
import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

from places import PUBLISHED

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project / "models/body"))
from measurements import HUB_Y, WHEELBASE  # noqa: E402

parser = argparse.ArgumentParser(description="Put the 3D models of the car's parts on the website.")
parser.add_argument("--without", default="", help="groups to leave out, such as unfinished ones: front,systems")
parser.add_argument("source", nargs="?", type=Path, default=project / "models")
parser.add_argument("target", nargs="?", type=Path, default=PUBLISHED)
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
OWN = "own"  # the group of parts that only the owner should know about
PRIVATE = "private/models"  # where these go, and what has the owner's photos on it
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


def publish(folder, groups):
    """Writes the list of these groups and parts, and copies the models that are not on the website yet."""
    (target / folder).mkdir(parents=True, exist_ok=True)
    found = {"groups": [], "parts": []}
    for group, (title, model, described) in groups.items():
        entry, colours = {"id": group, "title": title, "file": f"models/{group}.glb"}, {}
        paint = painted(group, model) if folder == PRIVATE else None
        if paint:
            model = source / "painted" / f"{group}.glb"
            entry["paint"] = f"{PRIVATE}/{group}.webp"
            shutil.copy(model.with_suffix(".webp"), target / entry["paint"])
            colours = {name: {key: part[key] for key in ("color", "colors") if part.get(key)} for name, part in paint["parts"].items()}
        if paint or group == OWN:
            entry["file"] = f"{PRIVATE}/{group}.glb"
        shutil.copy(model, target / entry["file"])
        found["groups"].append({**entry, "bytes": model.stat().st_size})
        found["parts"] += [{"node": name, "group": group, **part, **colours.get(name, {})} for name, part in described["parts"].items()]
        if group == "engine":
            found["motion"] = described.get("motion")  # how it runs, for models/engine/motion.mjs
        if group == "drivetrain":
            found["drive"] = with_wheels(described["motions"])  # how it turns in each gear, for web/src/viewer/car/drive.ts
    for part in found["parts"]:
        other, nodes = STAND_INS.get(part["group"], ("", []))
        if part["node"] in nodes and other in groups:
            part["standIn"] = True
    if (fords := source / "ford/ford.json").exists():  # what Ford fitted where this car has something else
        shutil.copy(fords.with_suffix(".glb"), target / "models/ford.glb")
        parts = json.loads(fords.read_text())["parts"]
        found["fords"] = {"file": "models/ford.glb", "parts": [{"node": node, **{key: part[key] for key in ("name", "change", "exact", "source")}} for node, part in parts.items()]}
    (target / folder / "models.json").write_text(json.dumps(found, ensure_ascii=False))
    return found


groups = {}
for group, title in {**GROUPS, OWN: "Alarm"}.items():
    models = sorted((source / group).glob("*.glb"))
    description = source / group / f"{group}.json"
    if not models or not description.exists() or group in unfinished:
        print(f"{group}: not there yet")
        continue
    scene, triangles = read_glb(models[0])
    names = {node.get("name") for node in scene["nodes"]}
    described = json.loads(description.read_text())
    for name in described["parts"].keys() - names:
        print(f"{group}: no node for {name}")
        del described["parts"][name]
    for node in scene["nodes"]:
        if "mesh" in node and node.get("name") not in described["parts"]:
            print(f"{group}: {node.get('name')} has no description")
    groups[group] = title, models[0], described
    print(f"{group}: {len(described['parts'])} parts, {triangles} triangles, {models[0].stat().st_size / 1e6:.1f} MB")

found = publish("models", {group: described for group, described in groups.items() if group != OWN})
if OWN in groups or (source / "painted").exists():
    shutil.rmtree(target / PRIVATE, ignore_errors=True)
    found = publish(PRIVATE, groups)

# What the guide cannot light up, by the rule of isSame in web/src/viewer/car/diagnosis.ts
known = {part["id"] for part in found["parts"]}
drawn = {(place["page"], place["fig"]) for part in found["parts"] for place in part.get("catalogue") or []}
unseen = [
    part["id"] for name in ("engine", "chassis", "body") for part in json.loads((project / f"docs/guide/{name}.json").read_text())["parts"]
    if not ({part["id"], *part.get("model", [])} & known or {(place["page"], place["fig"]) for place in part.get("catalogue", [])} & drawn)
]
print(f"{len(unseen)} parts of the guide have no model: {', '.join(unseen)}")
