"""Put the 3D models of the car's parts on the website.

Usage: python tools/models.py [--without group,group] [models-folder] [target-folder]

Collects the groups described in cars/<id>/models/FORMAT.md into models/ of the car's files for the website:
models.json with what is known about the parts, and their shapes as web/pack.mjs packs them. How single parts look
that their material's name does not tell is in cars/<id>/paint/looks.json. On the owner's computer private/models/ gets
the original groups, the comparison shapes, the parts in mine/own and the owner's photos. The public car uses
ford/as-built.json where available. tools/sight.py checks visibility separately for each car. Reports parts without
a node, nodes without a description and groups that are not there yet.
"""
import argparse
import copy
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from fnmatch import fnmatchcase
from pathlib import Path

from places import ABOUT, HERE, MINE, MODELS, PAINT, PUBLISHED, ROOT

parser = argparse.ArgumentParser(description="Put the 3D models of the car's parts on the website.")
parser.add_argument("--without", default="", help="groups to leave out, such as unfinished ones: front,systems")
parser.add_argument("source", nargs="?", type=Path, default=MODELS)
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
LOOKS = json.loads((PAINT / "looks.json").read_text()) if (PAINT / "looks.json").exists() else {"plain": [], "looks": {}}
PLAIN = re.compile("|".join(f"(?:{part})" for part in LOOKS["plain"]) or "$^")  # parts on which the photos are not shown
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


def painted(group, model, parts):
    """What tools/paint has made of a group, and whether its photos can be shown: they lie on this very model."""
    description = source / "painted" / f"{group}.json"
    if not description.exists():
        return None, False
    paint = json.loads(description.read_text())
    if all(PLAIN.fullmatch(f"{group}/{name}") for name in parts):
        return paint, False
    same = paint["source"] == hashlib.sha256(model.read_bytes()).hexdigest()
    if not same:
        print(f"{group}: changed since the photos were painted on it, so it stays plain until tools/paint has run again")
    return paint, same


def with_wheels(motions):
    """How everything behind the engine turns, and the road wheels with it: the front ones roll along."""
    sys.path.insert(0, str(source / "body"))
    from measurements import HUB_Y, WHEELBASE
    motions["axes"]["front-wheels"] = {"point": [0, HUB_Y, WHEELBASE / 2], "direction": motions["axes"]["rear-axle"]["direction"]}
    for end, axis in (("front", "front-wheels"), ("rear", "rear-axle")):
        for side in ("left", "right"):
            for part in ("wheel", "tyre"):
                motions["turns"][f"{part}-{end}-{side}"] = {**motions["turns"][f"half-shaft-{side}"], "axis": axis}
    return motions


def looks_of(group, name, part, paint):
    """How a part looks: the colours that it has in the photos, unless looks.json knows better, and its finishes."""
    seen = {key: paint["parts"][name][key] for key in ("color", "colors") if paint and paint["parts"].get(name, {}).get(key)}
    if PLAIN.fullmatch(f"{group}/{name}"):
        seen["plain"] = True
    looks = {}
    for pattern, look in [*LOOKS["looks"].items(), *((pattern, {"indoors": True}) for pattern in LOOKS.get("indoors", []))]:
        parts, _, material = pattern.partition(": ")
        if re.fullmatch(parts, f"{group}/{name}"):
            looks[material or "*"] = {**looks.get(material or "*", {}), **look}
    return {**seen, **({"looks": looks} if looks else {})}


def stripes_of(groups):
    """The painted bands that some versions of the car have, from its body or from what was measured on pictures of them."""
    own = PAINT / "stripes.json"
    return json.loads(own.read_text())["stripes"] if own.exists() else groups["body"][2].get("stripes") if "body" in groups else None


def texture(group):
    """What the photos show of a group, as its texture. That takes a few seconds, so it is only made when that is new."""
    picture, packed = source / "painted" / f"{group}.webp", source / "painted" / f"{group}.bc7"
    if not packed.exists() or packed.stat().st_mtime < picture.stat().st_mtime:
        from texture import compress
        compress(picture, packed)
    return packed


def split_shaft(drive):
    """The coupling turns with the gearbox. Each tube turns about its own pair of joints."""
    turns = drive["turns"]
    turns["propshaft-coupling"] = turns.pop("propshaft-slip-yoke")
    joints = drive["universal-joints"]
    middle = joints.pop("propshaft-joint-front")
    front = middle["centre"]
    middle["centre"] = [-0.018989, 0.225297, -0.305588]
    middle["partner"] = "propshaft-front"
    joints["propshaft-joint-middle"] = middle
    for end, a, b in [("front", front, middle["centre"]), ("rear", middle["centre"], joints["propshaft-joint-rear"]["centre"])]:
        axis = "propshaft-" + end
        delta = [y - x for x, y in zip(a, b)]
        length = sum(x * x for x in delta) ** 0.5
        drive["axes"][axis] = {"point": a, "direction": [x / length for x in delta]}
        turns[axis] = {**turns["propshaft"], "axis": axis}
    # Drive.crossOf uses this axis for the forks on the rear tube.
    turns["propshaft"]["axis"] = "propshaft-rear"


def publish(folder, groups):
    """Writes the list of these groups and parts, and packs their shapes."""
    plans = target / folder / "apart.json"
    kept = plans.read_bytes() if plans.exists() else None
    shutil.rmtree(target / folder, ignore_errors=True)
    (target / folder).mkdir(parents=True)
    if kept:
        plans.write_bytes(kept)
    factory = source / "ford/as-built.json"
    spec = json.loads(factory.read_text()) if folder != PRIVATE and factory.exists() else {"omit": [], "parts": {}}
    found = {"groups": [], "parts": []}
    models = []
    for group, (title, model, described) in groups.items():
        entry = {"id": group, "title": title}
        paint, shown = painted(group, model, described["parts"]) if folder == PRIVATE else (None, False)
        if shown:
            model = source / "painted" / f"{group}.glb"
            entry["paint"] = f"{folder}/{group}.bc7"
            shutil.copy(texture(group), target / entry["paint"])
        found["groups"].append(entry)
        omit = [name for name in described["parts"] if any(fnmatchcase(f"{group}/{name}", pattern) for pattern in spec["omit"])]
        models.append({"id": group, "model": str(model), "omit": omit})
        found["parts"] += [{"node": name, "group": group, **part, **looks_of(group, name, part, paint)} for name, part in described["parts"].items() if name not in omit]
        if group == "engine":
            found["motion"] = described.get("motion")  # how it runs, for web/src/viewer/car/motion.mjs
        if group == "drivetrain":
            found["drive"] = with_wheels(copy.deepcopy(described["motions"]))  # how it turns in each gear, for web/src/viewer/car/drive.ts
    take = {key: part for key, part in spec["parts"].items() if part["group"] in groups}
    if take:
        models.append({"model": str(source / "ford/ford.glb"), "take": take})
        found["parts"].extend({**part, **looks_of(part["group"], part["node"], part, None)} for part in take.values())
        if "drive" in found:
            split_shaft(found["drive"])
    for part in found["parts"]:
        other, nodes = STAND_INS.get(part["group"], ("", []))
        if part["node"] in nodes and other in groups:
            part["standIn"] = True
    if (fits := source.parent / "fits.json").exists():  # which parts it has in common with another car
        found["base"] = {"car": json.loads(ABOUT.read_text())["base"], **json.loads(fits.read_text())}
    if stripes := stripes_of(groups):
        found["stripes"] = stripes
    if folder == PRIVATE and (fords := source / "ford/ford.json").exists():  # what Ford fitted where this car has something else
        shutil.copy(fords.with_suffix(".glb"), target / folder / "ford.glb")
        parts = json.loads(fords.read_text())["parts"]
        found["fords"] = {"file": f"{folder}/ford.glb", "parts": [{"node": node, **{key: part[key] for key in ("name", "change", "exact", "source")}} for node, part in parts.items()]}
    for part in found["parts"]:
        part.pop("source", None)  # that is for who works on the models. The website only says how exact a part is
    (target / folder / "models.json").write_text(json.dumps(found, ensure_ascii=False))
    with tempfile.NamedTemporaryFile("w", suffix=".json") as listed:
        json.dump({"groups": models}, listed)
        listed.flush()
        subprocess.run(["node", ROOT / "web/pack.mjs", listed.name, target / folder], check=True)
    return found


groups = {}
for group, title in {**GROUPS, OWN: "Alarm"}.items():
    folder = MINE / OWN if group == OWN else source / group
    models = sorted(folder.glob("*.glb"))
    description = folder / f"{group}.json"
    if not models or not description.exists() or group in unfinished:
        if not (HERE / "fits.json").exists():  # or it comes from another car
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
    publish(PRIVATE, groups)

subprocess.run([sys.executable, ROOT / "tools/sight.py"], check=True)  # from where each part can be seen
if not (HERE / "guide").exists():
    sys.exit()
# What the guide cannot light up, by the rule of isSame in web/src/viewer/car/diagnosis.ts
known = {part["id"] for part in found["parts"]}
drawn = {(place["page"], place["fig"]) for part in found["parts"] for place in part.get("catalogue") or []}
unseen = [
    part["id"] for name in ("engine", "chassis", "body") for part in json.loads((HERE / f"guide/{name}.json").read_text())["parts"]
    if not ({part["id"], *part.get("model", [])} & known or {(place["page"], place["fig"]) for place in part.get("catalogue", [])} & drawn)
]
print(f"{len(unseen)} parts of the guide have no model: {', '.join(unseen)}")
