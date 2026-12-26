"""Check circuits.json against FORMAT.md, the guide, the looms and the pages it names. Usage: python3 cars/1983-gt-coupe/circuits/check.py"""
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "tools"))
from places import MORE_PHOTOS, ORIGINALS

here = Path(__file__).resolve().parent
root = here.parent
LIVE = {"always", "key I", "key II", "key III", "lights", "lights, key I", "engine running", "unknown"}
LETTERS = set("ABGKMNOPRVY")
FOLDERS = {"owner's manual": "owner"}
CIRCUIT = {"id", "name", "es", "problems", "live", "ways", "measure", "notes", "sources"}
STEP = [({"part"}, {"part", "at"}), ({"name"}, {"name", "at", "node"}), ({"wire", "loom", "sure", "source"}, {"wire", "loom", "sure", "source", "book", "nodes", "note"}), ({"earth"}, {"earth"})]
faults = []


def complain(where, what):
    faults.append(f"{where}: {what}")


def source(where, text):
    found = re.fullmatch(r"(manual|catalogue|owner's manual) (\d+)|photo (\d{6})|(photos|general|diagram|german diagram)", text)
    if not found:
        return complain(where, f"odd source {text!r}")
    book, page, time, _ = found.groups()
    if book and not (root.parents[1] / f"docs/{FOLDERS.get(book, book)}/pages/p{int(page):03d}.jpg").exists():
        complain(where, f"no page {text}")
    if time and not any((folder / f"20261224_{time}.jpg").exists() for folder in (ORIGINALS, MORE_PHOTOS)):
        complain(where, f"no photo {time}")


def colour(where, text):
    letters = text.split("-")
    if not set(letters) <= LETTERS or len(letters) != len(set(letters)):
        complain(where, f"odd colour {text!r}")


guides = [json.loads((root / f"guide/{name}.json").read_text()) for name in ("engine", "chassis", "body")]
parts = {p["id"] for g in guides for p in g["parts"]}
problems = {p["id"] for g in guides for p in g["problems"]}
looms = set(json.loads((root / "models/wiring/wiring.json").read_text())["parts"])
nodes = {n for f in (root / "models").glob("*/*.json") if f.stem == f.parent.name for n in json.loads(f.read_text()).get("parts", {})}
data = json.loads((here / "circuits.json").read_text())
sure, used, ids = {}, set(), [c["id"] for c in data["circuits"]]
for name in {i for i in ids if ids.count(i) > 1}:
    complain(name, "used twice")
for circuit in data["circuits"]:
    where = circuit["id"]
    if circuit.keys() != CIRCUIT:
        complain(where, f"fields {sorted(circuit.keys() ^ CIRCUIT)}")
    if circuit["live"] not in LIVE:
        complain(where, f"live {circuit['live']!r}")
    for problem in circuit["problems"]:
        if problem not in problems:
            complain(where, f"no problem {problem}")
    if not circuit["measure"] or not circuit["sources"] or not all(way["steps"] for way in circuit["ways"]):
        complain(where, "something is empty")
    for text in circuit["sources"]:
        source(where, text)
    for way in circuit["ways"]:
        for number, step in enumerate(way["steps"], 1):
            there = f"{where}, {way['name']}, step {number}"
            if not any(needed <= step.keys() <= allowed for needed, allowed in STEP):
                complain(there, f"fields {sorted(step)}")
            if step.get("part", next(iter(parts))) not in parts:
                complain(there, f"no part {step['part']}")
            if step.get("node", next(iter(looms))) not in looms:
                complain(there, f"no node {step['node']}")
            used.add(step.get("node"))
            if "wire" not in step:
                continue
            sure[step["sure"]] = sure.get(step["sure"], 0) + 1
            used |= set(step["loom"])
            for loom in set(step["loom"]) - looms:
                complain(there, f"no loom {loom}")
            for node in set(step.get("nodes", [])) - nodes:
                complain(there, f"no node {node}")
            if step["sure"] not in ("certain", "likely", "unknown") or (step["sure"] == "unknown") != (step["wire"] == ""):
                complain(there, f"{step['wire']!r} can't be {step['sure']}")
            if step["wire"]:
                colour(there, step["wire"])
                source(there, step["source"])
            if step["sure"] == "certain" and not step["source"].startswith("photo "):
                complain(there, "certain without a photo")
            if "book" in step:
                colour(there, step["book"])
for loom in sorted(looms - used):
    print(f"note: no circuit runs through {loom}")
print(f"{len(ids)} circuits, wires: {sure}, {len(faults)} faults")
print("\n".join(faults))
sys.exit(bool(faults))
