"""Check the files of the diagnosis guide against FORMAT.md. Usage: python3 cars/1983-gt-coupe/guide/check.py"""
import json
import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
PART = {"id", "name", "es", "does", "where", "model", "photo", "spot", "catalogue", "manual", "values"}
PROBLEM = {"id", "area", "name", "es", "also", "stop", "first", "checks"}
CHECK = {"id", "name", "part", "do", "good", "bad", "fix", "care", "source"}
SOURCE = re.compile(r"(manual|catalogue|owner's manual) \d+$|photos$|noises$|general$")
faults = []


def complain(where, what):
    faults.append(f"{where}: {what}")


def fields(entry, allowed, needed, where):
    for name in sorted(entry.keys() - allowed):
        complain(where, f"unknown field {name}")
    for name in sorted(needed - {k for k, v in entry.items() if v}):
        complain(where, f"{name} is missing or empty")


files = sorted(here.glob("*.json"))
guides = {f.name: json.loads(f.read_text()) for f in files}
removals = guides.pop("removal.json")["parts"]
parts, problems, models = {}, {}, {}
for name, guide in guides.items():
    for part in guide["parts"]:
        where = f"{name} part {part.get('id')}"
        fields(part, PART, {"id", "name", "es", "does", "where"}, where)
        if part["id"] in parts:
            complain(where, f"also in {parts[part['id']]}")
        parts[part["id"]] = name
        models[part["id"]] = set(part.get("model", [])) | {part["id"]}
        for value in part.get("values", []):
            if not SOURCE.match(value.get("source", "")):
                complain(where, f"value without a proper source: {value}")
        for page in part.get("catalogue", []):
            if not (here.parents[2] / f"docs/catalogue/pages/p{page['page']:03d}.jpg").exists():
                complain(where, f"no catalogue page {page['page']}")
        if ("spot" in part) and ("photo" not in part):
            complain(where, "a spot without a photo")
model_file = here.parents[2] / "web/public/cars" / here.parent.name / "models/models.json"
nodes = {part["node"] for part in json.loads(model_file.read_text())["parts"]}
seen = set()
for entry in removals:
    part = entry.get("id")
    where = f"removal.json part {part}"
    fields(entry, {"id", "before", "off", "then", "source"}, {"id", "then", "source"}, where)
    if part not in parts:
        complain(where, "unknown part")
    if part in seen:
        complain(where, "duplicate removal")
    seen.add(part)
    for key in ("before", "off", "source"):
        if not isinstance(entry.get(key), list):
            complain(where, f"{key} must be a list")
    for node in entry.get("off") or []:
        if node not in nodes:
            complain(where, f"unknown node {node}")
        if node in models.get(part, set()):
            complain(where, f"part in its own off list: {node}")
    for source in entry.get("source") or []:
        if not re.fullmatch(r"manual \d+|general", source):
            complain(where, f"odd source {source!r}")

used = set()
for name, guide in guides.items():
    for problem in guide["problems"]:
        where = f"{name} problem {problem.get('id')}"
        fields(problem, PROBLEM, {"id", "area", "name", "es", "first", "checks"}, where)
        if problem["id"] in problems:
            complain(where, f"also in {problems[problem['id']]}")
        problems[problem["id"]] = name
        ids = [check.get("id") for check in problem["checks"]]
        if len(ids) != len(set(ids)):
            complain(where, "two checks with the same id")
        for check in problem["checks"]:
            there = f"{where}, check {check.get('id')}"
            fields(check, CHECK, {"id", "name", "part", "do", "good", "bad", "source"}, there)
            used.add(check.get("part"))
            if check.get("part") not in parts:
                complain(there, f"unknown part {check.get('part')}")
            for source in check.get("source", []):
                if not SOURCE.match(source):
                    complain(there, f"odd source {source!r}")
for part in sorted(parts.keys() - used):
    print(f"note: no check uses {part}")
print(f"{len(parts)} parts, {len(problems)} problems, {len(removals)} removals, {len(faults)} faults")
print("\n".join(faults))
sys.exit(bool(faults))
