"""Put the comparison with what Ford built on the website: what is out of line, and what was changed.

Usage: python tools/alignment.py, after the models have changed as well

Reads cars/<id>/mine/alignment, laid out as in its FORMAT.md, and writes private/alignment/ for the owner's website:

  alignment.json   everything in one file, as web/src/data/alignment.ts describes it
  *.webp           close-ups of what was changed, *-ford.webp of the same places on an original car

Reports what is measured and out of line but has no words in lines.json.
"""
import json
import math
import shutil
import sys
from fnmatch import fnmatch

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from closeup import close_up
from places import HERE, MINE, PRIVATE, PUBLISHED

docs, published = MINE / "alignment", PRIVATE / "alignment"
target = published.with_name("alignment.new")  # takes its place at the end, so that a failure leaves the site as it was
UNITS = {"degrees": "°"}

original = json.loads((docs / "original.json").read_text())
measured = {"values": []}
words = {"note": "How far things stand out of line is still being measured in your photos.", "ways": {}, "pieces": [], "lines": []}
if (docs / "measured.json").exists():  # what was changed can be shown without it
    measured, words = (json.loads((docs / f"{name}.json").read_text()) for name in ("measured", "lines"))
values = {value["id"]: value for value in measured["values"]}
geometry = {value["id"]: value for value in original["geometry"]}
published_parts = json.loads((PUBLISHED / "models/models.json").read_text())["parts"]
models = {part["node"]: part for part in published_parts}
guide = {part["id"]: part for file in (HERE / "guide").glob("*.json") for part in json.loads(file.read_text())["parts"]}


def parts_of(choice):
    """The parts that a piece or a line in lines.json is about. A pattern there may have the group before it: "inside/*"."""
    def is_among(part, patterns):
        return any(fnmatch(name, pattern) for pattern in patterns for name in (part["node"], f"{part['group']}/{part['node']}"))
    wanted = [part for part in published_parts if part["group"] in choice.get("groups", []) or is_among(part, choice.get("nodes", []))]
    return [part for part in wanted if not is_among(part, choice.get("except", []))]


def nodes_named(name):
    """The nodes for a part of the guide or of the models, by the rule of isSame in web/src/viewer/car/diagnosis.ts, or a node itself."""
    known = guide.get(name, {})
    ids = {name, *known.get("model", [])}
    places = {(place["page"], place["fig"]) for place in known.get("catalogue", [])}
    found = [node for node, part in models.items()
             if part["id"] in ids or any((place["page"], place["fig"]) in places for place in part.get("catalogue") or [])]
    return found or [node for node in models if node == name]


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def amount(value, unit, off=None):
    """A value with its error or tolerance: "2.3° ± 0.4°"."""
    sign = UNITS.get(unit, f" {unit}")
    return f"{number(value)}{sign}" if not off else f"{number(value)}{sign} ± {number(off)}{sign}"


def reading(name):
    """What is measured, beside what it should be."""
    now, should = values[name], geometry[name]
    ways = words["ways"].get(name)  # what a positive and a negative value mean, in words
    text = amount(abs(now["value"]) if ways else now["value"], now["unit"], now["error"])
    if ways and now["value"]:
        text += f" {ways[now['value'] < 0]}"
    return {"what": now["what"], "now": text, "should": "" if should["value"] is None else amount(should["value"], should["unit"], should.get("tolerance")), "source": [should["source"]],
            "measured": now["how"], "known": should.get("how") or ""}


def in_words(name):
    """What is measured without its error, and what Ford has: "375 mm · Ford 350 mm"."""
    now, should, ways = values[name], geometry[name], words["ways"].get(name)
    text = amount(abs(now["value"]) if ways else now["value"], now["unit"])
    if ways:
        return f"{text} {ways[now['value'] < 0]}" if now["value"] else text
    return f"{text} · Ford {amount(should['value'], should['unit'])}" if should["value"] else text


def ruler(name):
    """Where to draw what is measured on the car: a line as it is, and one as Ford has it. Metres in the car."""
    plan = words["rulers"].get(name)
    if not plan:
        return None
    entry = {"label": plan.get("label") or in_words(name)}
    if "spot" in plan:
        return entry | {"spot": plan["spot"]}

    def line(measure):
        if "ends" in plan:  # it is moved, at each end by its share
            return np.array([np.array(end["at"]) + np.array(plan["along"]) * measure(end.get("value", name)) * end.get("share", 1) / 1000 for end in plan["ends"]])
        if "arms" in plan:  # it is turned
            return np.array(plan["pivot"]) + Rotation.from_rotvec(np.array(plan["axis"]) * math.radians(measure(name))).apply(plan["arms"])
        return np.array([plan["from"], np.array(plan["from"]) + np.array(plan["along"]) * measure(name) / 1000])  # a length

    now = line(lambda value: values[value]["value"])
    should = line(lambda value: plan.get("enough") or geometry.get(value, {}).get("value") or 0)
    entry |= {"is": now.round(5).tolist(), "by": (now - should if "enough" not in plan else 0 * now).round(5).tolist()}
    if "stroke" in plan:  # two lengths stand beside each other
        should += 2 * np.array(plan["stroke"])
        entry["stroke"] = plan["stroke"]
    return entry | {"should": should.round(5).tolist()}


def nodes_for(names):
    return sorted({node for name in names for node in nodes_named(name)})


def is_straight(name):
    now, should = values[name], geometry[name]
    return abs(now["value"] - should["value"]) <= max(2 * now["error"], should.get("tolerance") or 0)


known = [name for name in values if name in geometry and geometry[name].get("value") is not None]
told = {name for line in words["lines"] for name in line["values"]}
shutil.rmtree(target, ignore_errors=True)
target.mkdir(parents=True)

pieces = [{key: piece[key] for key in ("id", "name", "modelled", "still", "pivot", "turn", "shift") if key in piece} | {"nodes": [f"{part['group']}:{part['node']}" for part in parts_of(piece)]} for piece in words["pieces"]]
lines = []
for line in words["lines"]:
    entry = {key: line[key] for key in ("id", "short", "title", "far", "level", "means", "check")}
    entry |= {key: line[key] for key in ("piece", "look") if key in line}
    if "nodes" in line:
        entry["nodes"] = list(dict.fromkeys(part["node"] for part in parts_of(line)))
    drawn = [ruler(name) for name in line.get("rulers", line["values"])]
    lines.append(entry | {"readings": [reading(name) for name in line["values"]], "rulers": [entry for entry in drawn if entry]})
changes = []
for change in original["changed"]:
    entry = {key: change[key] for key in ("id", "name", "now", "ford", "effect", "verdict", "sure")}
    entry |= {"catalogue": change.get("catalogue", []), "nodes": nodes_for(change["parts"]), "asNew": change.get("as new", False)}
    if change.get("photos"):
        entry["picture"] = f"{change['id']}.webp"
        close_up(change["photos"][0]).save(target / entry["picture"], quality=80)
    if reference := change.get("reference"):
        entry["reference"] = f"{change['id']}-ford.webp"
        picture = Image.open(docs / f"reference/{reference['picture']}.jpg")
        left, top, right, bottom = reference["box"]
        picture.crop((left * picture.width, top * picture.height, right * picture.width, bottom * picture.height)).save(target / entry["reference"], quality=85)
    changes.append(entry)
order = ["put right", "watch", "fine"]
changes.sort(key=lambda change: order.index(change["verdict"]))
result = {
    "note": words["note"], "pieces": pieces, "lines": lines, "changes": changes,
    "unchanged": [{key: part[key] for key in ("name", "why")} | {"nodes": nodes_for(part["parts"])} for part in original["unchanged"]],
    "straight": [reading(name) | {"ruler": ruler(name)} for name in known if name not in told and is_straight(name)],
    "gaps": [{"what": gap["what"], "how": gap["how"]} for gap in measured.get("missing", [])],
}
(target / "alignment.json").write_text(json.dumps(result, ensure_ascii=False))
shutil.rmtree(published, ignore_errors=True)
target.rename(published)
print(f"{len(lines)} out of line, {len(result['straight'])} in line, {len(result['gaps'])} unknown, {len(changes)} changed")
for name in known:
    if name not in told and not is_straight(name):
        print(f"no words for {reading(name)}", file=sys.stderr)
for name in values.keys() - set(known):
    print(f"nothing to compare {name} with", file=sys.stderr)
