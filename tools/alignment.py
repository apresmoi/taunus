"""Put the comparison with what Ford built on the website: what is out of line, and what was changed.

Usage: python tools/alignment.py, after the models have changed as well

Reads docs/alignment, laid out as in docs/alignment/FORMAT.md, and writes web/public/alignment/:

  alignment.json   everything in one file, as web/src/alignment.ts describes it
  *.webp           close-ups of what was changed, *-ford.webp of the same places on an original car

Reports what is measured and out of line but has no words in lines.json.
"""
import json
import shutil
import sys
from fnmatch import fnmatch
from pathlib import Path

from PIL import Image

from closeup import close_up

root = Path(__file__).resolve().parent.parent
docs, published = root / "docs/alignment", root / "web/public/alignment"
target = published.with_name("alignment.new")  # takes its place at the end, so that a failure leaves the site as it was
UNITS = {"degrees": "°"}

original = json.loads((docs / "original.json").read_text())
measured = {"values": []}
words = {"note": "How far things stand out of line is still being measured in your photos.", "ways": {}, "pieces": [], "lines": []}
if (docs / "measured.json").exists():  # what was changed can be shown without it
    measured, words = (json.loads((docs / f"{name}.json").read_text()) for name in ("measured", "lines"))
values = {value["id"]: value for value in measured["values"]}
geometry = {value["id"]: value for value in original["geometry"]}
models = {node: part for file in (root / "models").glob("*/*.json") if file.stem == file.parent.name
          for node, part in json.loads(file.read_text())["parts"].items()}
groups = {node: file.stem for file in (root / "models").glob("*/*.json") if file.stem == file.parent.name
          for node in json.loads(file.read_text())["parts"]}
guide = {part["id"]: part for file in (root / "docs/guide").glob("*.json") for part in json.loads(file.read_text())["parts"]}


def nodes_of(choice):
    """The nodes of the 3D models that a piece in lines.json is made of."""
    wanted = [node for node in models if groups[node] in choice.get("groups", []) or any(fnmatch(node, name) for name in choice.get("nodes", []))]
    return [node for node in wanted if not any(fnmatch(node, name) for name in choice.get("except", []))]


def nodes_named(name):
    """The nodes for a part of the guide or of the models, by the rule of isSame in web/src/car.ts."""
    known = guide.get(name, {})
    ids = {name, *known.get("model", [])}
    places = {(place["page"], place["fig"]) for place in known.get("catalogue", [])}
    return [node for node, part in models.items()
            if part["id"] in ids or any((place["page"], place["fig"]) in places for place in part.get("catalogue") or [])]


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


def nodes_for(names):
    return sorted({node for name in names for node in nodes_named(name)})


def is_straight(name):
    now, should = values[name], geometry[name]
    return abs(now["value"] - should["value"]) <= max(2 * now["error"], should.get("tolerance") or 0)


known = [name for name in values if name in geometry and geometry[name].get("value") is not None]
told = {name for line in words["lines"] for name in line["values"]}
shutil.rmtree(target, ignore_errors=True)
target.mkdir(parents=True)

pieces = [{key: piece[key] for key in ("id", "name", "modelled", "pivot", "turn", "shift")} | {"nodes": nodes_of(piece)} for piece in words["pieces"]]
lines = []
for line in words["lines"]:
    entry = {key: line[key] for key in ("id", "title", "far", "level", "means", "check")}
    entry |= {key: line[key] for key in ("piece", "look") if key in line}
    if "nodes" in line:
        entry["nodes"] = nodes_of(line)
    lines.append(entry | {"readings": [reading(name) for name in line["values"]]})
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
    "straight": [reading(name) for name in known if name not in told and is_straight(name)],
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
