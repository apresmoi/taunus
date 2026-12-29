"""Put every Ford on the website.

Usage: python tools/family.py

Reads docs/family/family.json and the facts beside it, and the bodies in cars/<id>/models/body. Writes
web/public/family.json: the versions with their colours, and for each that has a 3D body its upholsteries, and a drawing
of its side, cut out of that body as flat areas: paint, glass, lamps and so on.
"""
import json
import re
import sys

import cv2
import numpy as np
import trimesh

from places import DOCS, ROOT
from trims import trims

FAMILY = DOCS / "family"
PIXEL = 0.004  # metres
KINDS = [  # what the materials of the bodies are in a drawing, the first that fits
    ("paint", r"paint"), ("glass", r"glass"), ("tyre", r"tyre"), ("metal", r"alloy|chrome|steel|mirror|aluminium"),
    ("orange", r"orange"), ("red", r"^red"), ("clear", r"clear|yellow"), ("dark", r"."),
]
COARSE = 1.6  # pixels by which an outline may be simplified
LEAST = 24  # square pixels of an area that is worth drawing


def colours():
    """All paints by their ids: the code, with the year from which on it meant that, if it meant several things."""
    found = {}
    for name in ("argentina", "europe"):
        for colour in json.loads((FAMILY / f"{name}.json").read_text())["colours"]:
            code = colour["code"] and re.split(r"[ (]", str(colour["code"]))[0]
            named = colour["name"].split(" / ")
            entry = {
                "code": colour["code"], "name": colour["name"], "en": colour["en"], "hex": colour["hex"].lower(), "kind": colour["kind"],
                "from": int(str(colour["from"])[:4]), "to": int(str(colour["to"])[:4]), "market": name, "versions": colour["versions"],
            }
            if re.match(r"(?i)(name )?estimate", colour["hex_from"]):
                entry["guessed"] = True
            found[f"{name[:2]}-{code or named[0].lower().replace(' ', '-')}-{entry['from']}"] = entry
    by_name = {}
    for entry in found.values():
        by_name.setdefault(entry["name"], entry["hex"])
    for entry in found.values():  # "Rojo Cardenal / Negro Ebano" is one paint above the other
        first, _, second = entry["name"].partition(" / ")
        if entry["market"] == "argentina" and second in by_name:
            entry["second"] = by_name[second]
    return found


def paints_of(version, paints):
    """The ids of the paints of a version, and the colours of its stripes on them."""
    wanted, own = version["colours"], version["id"]
    if isinstance(wanted, str):
        chosen = [key for key, paint in paints.items() if (own if wanted == "all" else wanted) in paint["versions"]]
    else:
        chosen = [next(key for key, paint in paints.items() if paint["code"] == code and own in paint["versions"]) for code in wanted]
    stripes = {key: version["stripes"][paints[key]["code"]] for key in chosen if paints[key]["code"] in version.get("stripes", {})}
    first = next((key for key in chosen if paints[key]["code"] == version.get("first")), chosen[0] if chosen else None)
    return {"colours": chosen, "first": first, **({"stripes": stripes} if stripes else {})}


def drawing(car, version):
    """The side of a car, as outlines in centimetres for each kind of surface. Its nose points to the left."""
    folder = ROOT / "cars" / car / "models/body"
    described = json.loads((folder / "body.json").read_text())["parts"]
    scene = trimesh.load_scene(next(folder.glob("*.glb")), process=False)
    points, faces, kinds, count = [], [], [], 0
    parents = scene.graph.transforms.parents
    for node in scene.graph.nodes_geometry:
        part = node
        while part not in described:
            part = parents[part]
        versions = described[part].get("versions")
        if versions and version not in versions:
            continue
        matrix, name = scene.graph[node]
        mesh = scene.geometry[name]
        material = mesh.visual.material.name
        points.append(trimesh.transform_points(mesh.vertices, matrix))
        faces.append(mesh.faces + count)
        kinds.append(np.full(len(mesh.faces), next(k for k, (_, pattern) in enumerate(KINDS) if re.search(pattern, material))))
        count += len(mesh.vertices)
    mesh = trimesh.Trimesh(np.vstack(points), np.vstack(faces), process=False)
    kinds = np.concatenate(kinds)
    low, high = mesh.bounds
    along, up = np.arange(high[2], low[2], -PIXEL), np.arange(high[1], 0, -PIXEL)
    z, y = np.meshgrid(along, up)
    origins = np.stack([np.full(z.size, high[0] + 1), y.ravel(), z.ravel()], 1)
    hit = mesh.ray.intersects_first(origins, np.tile([-1.0, 0, 0], (z.size, 1)))
    seen = np.where(hit >= 0, kinds[hit], -1).reshape(z.shape)
    areas, bands = {}, {}
    for stripe in stripes_of(car):  # the ones on the side, over the paint
        if version in stripe["versions"] and stripe["place"] in ("side", "around"):
            (low_y, high_y), (rear, front) = stripe["height"], stripe["along"]
            inside = (seen == 0) & (y >= low_y) & (y < high_y) & (z >= rear) & (z < front)
            bands[stripe["colour"]] = bands.get(stripe["colour"], False) | inside
    for k, (kind, _) in enumerate(KINDS):
        # The paint is one area below everything else. So no gap opens between two outlines.
        mask = (seen >= 0) if kind == "paint" else seen == k
        path = outline(mask.astype(np.uint8))
        if path:
            areas[kind] = path
        for colour, band in bands.items() if kind == "paint" else ():
            areas[colour] = outline(band.astype(np.uint8))
    return {"size": [round(seen.shape[1] * PIXEL * 100), round(seen.shape[0] * PIXEL * 100)], "areas": areas}


def stripes_of(car):
    """The painted bands of a car's versions, as tools/models.py finds them."""
    own = ROOT / "cars" / car / "paint/stripes.json"
    body = json.loads((ROOT / "cars" / car / "models/body/body.json").read_text())
    return json.loads(own.read_text())["stripes"] if own.exists() else body.get("stripes", [])


def outline(mask):
    big = cv2.GaussianBlur(cv2.resize(mask * 255, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), (0, 0), 1.2)
    contours, _ = cv2.findContours((big > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    path = ""
    for contour in contours:
        if cv2.contourArea(contour) < LEAST * 4:
            continue
        line = cv2.approxPolyDP(contour, COARSE * 2, True)[:, 0] * PIXEL * 50
        path += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in line) + "Z"
    return path


def main():
    family = json.loads((FAMILY / "family.json").read_text())
    lines = {line["id"] for line in family["lines"]}
    groups = {group["id"] for group in family["groups"]}
    if len(lines) != len(family["lines"]) or len(groups) != len(family["groups"]):
        raise ValueError("Duplicate line or group")
    for group in family["groups"]:
        if group["line"] not in lines:
            raise ValueError(f"Unknown line for {group['id']}")
    if len({version["id"] for version in family["versions"]}) != len(family["versions"]):
        raise ValueError("Duplicate version")
    facts = {entry["id"]: entry for entry in json.loads((FAMILY / "argentina.json").read_text())["versions"]}
    paints = colours()
    drawings = {}
    for version in family["versions"]:
        if version["group"] not in groups:
            raise ValueError(f"Unknown group for {version['id']}")
        start, _, end = version["years"].partition("–")
        last = int(start[:-len(end)] + end) if end else int(start)
        version.update(start=int(start), end=last + 100 if last < int(start) else last)
        if entry := facts.get(version["id"]):
            version["sources"] = entry["sources"][:4]
            version["gears"] = [box.split()[0] for box in entry["gearboxes"] if not re.search("unverified|tentative", box)]
            if built := entry.get("production_group_including_derivatives"):
                version["built"] = built
        version.update(paints_of(version, paints))
        if "car" not in version:
            continue
        if not version["first"] or not version.get("version"):
            raise ValueError(f"Missing paint or body version for {version['id']}")
        key = f"{version['car']}/{version['version']}"
        if key not in drawings:
            print(key, flush=True)
            drawings[key] = drawing(version["car"], version["version"])
    used = {key for version in family["versions"] for key in version["colours"]}
    kept = {key: {k: v for k, v in paint.items() if k not in ("versions", "market")} for key, paint in paints.items() if key in used}
    result = {"lines": family["lines"], "groups": family["groups"], "versions": family["versions"], "colours": kept, "drawings": drawings, "trims": trims()}
    target = ROOT / "web/public/family.json"
    target.write_text(json.dumps(result, ensure_ascii=False) + "\n")
    print(f"{len(result['versions'])} versions, {len(kept)} colours, {len(drawings)} drawings, {target.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    sys.exit(main())
