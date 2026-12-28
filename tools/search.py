"""Put the words for looking up the car's parts on the website.

Usage: python3 tools/search.py, after tools/models.py

Reads cars/<id>/search/parts.json and hoses.json, laid out as in cars/<id>/search/FORMAT.md, and writes
search/search.json for the website: what to search for each part of the 3D models with, and the sizes of
what is sold by its size. Reports parts without words, and words for parts that are not there.
"""
import json
import sys
from difflib import SequenceMatcher
from fnmatch import fnmatchcase

from places import HERE, MODELS, PRIVATE, PUBLISHED

source, target = HERE / "search", PUBLISHED / "search"
LONGEST = 60  # characters in a search for MercadoLibre
SURE = {"measured", "book", "usual", "guess"}

published = json.loads((PUBLISHED / "models/models.json").read_text())
models = published["parts"]
# Both cars use the same index. Keep the public description first for shared names.
owner = PRIVATE / "models/models.json"
if owner.exists():
    originals = json.loads(owner.read_text())["parts"]
elif (MODELS / "ford/as-built.json").exists():
    # A public checkout has the source groups, but no private build.
    originals = []
    for group in published["groups"]:
        name = group["id"]
        parts = json.loads((MODELS / name / f"{name}.json").read_text())["parts"]
        originals.extend({"group": name, "node": node, **part} for node, part in parts.items())
else:
    originals = []
known = {(part["group"], part["node"]) for part in models}
models.extend(part for part in originals if part["group"] != "own" and (part["group"], part["node"]) not in known)
words, hoses = (json.loads(file.read_text())["parts"] if file.exists() else {} for file in (source / "parts.json", source / "hoses.json"))


def names_of(part):
    """What a key in the two files can call a part."""
    return f"{part['group']}:{part['node']}", part["node"]


def key_for(entries, part):
    """The key that says most exactly which part it is about."""
    keys = [key for key in entries if any(fnmatchcase(name, key) for name in names_of(part))]
    return max(keys, key=lambda key: (":" in key, "*" not in key, len(key)), default=None)


def likest(known):
    """The part of the 3D models that a part of the guide is about, by the rule of isSame in web/src/viewer/car/diagnosis.ts."""
    places = {(place["page"], place["fig"]) for place in known.get("catalogue", [])}
    same = [part for part in models if part["id"] in (known["id"], *known.get("model", []))
            or any((place["page"], place["fig"]) in places for place in part.get("catalogue") or [])]
    return max(same, key=lambda part: SequenceMatcher(None, part["name"].split(",")[0].lower(), known["name"].lower()).ratio(), default=None)


entries, numbers, found, missing = [], {}, {}, []
for part in models:
    word, hose = keys = key_for(words, part), key_for(hoses, part)
    if keys == (None, None):
        missing.append(part["node"])
        continue
    if keys not in numbers:
        entry, sizes = dict(words.get(word, {})), dict(hoses.get(hose, {}))
        entry["key"] = word or hose
        # What is sold by its size is found by its size, and then the words for this car still help.
        entry["shops"] = list(dict.fromkeys(sizes.pop("shops", []) + entry.get("shops", [])))
        if sizes:
            entry["size"] = sizes
        numbers[keys] = len(entries)
        entries.append(entry)
    full, node = names_of(part)
    found[full if any(key and ":" in key for key in keys) else node] = numbers[keys]
for file in (HERE / "guide").glob("*.json"):
    for known in json.loads(file.read_text())["parts"]:
        if "name" not in known:                             # removal.json only says what has to come off first
            continue
        part = likest(known)
        if part and part["node"] not in missing:
            found.setdefault(known["id"], numbers[key_for(words, part), key_for(hoses, part)])

target.mkdir(parents=True, exist_ok=True)
(target / "search.json").write_text(json.dumps({"entries": entries, "parts": found}, ensure_ascii=False))
print(f"{len(models) - len(missing)} of {len(models)} parts have words, {len(hoses)} hoses and the like have sizes")
if missing:
    print(f"no words for {', '.join(missing[:20])}{' and others' if len(missing) > 20 else ''}")

names = {name for part in models for name in names_of(part)}
faults = [f"{file}: no part is called {key}" for file, entries in (("parts.json", words), ("hoses.json", hoses)) for key in entries if not any(fnmatchcase(name, key) for name in names)]
faults += [f"{key}: longer than {LONGEST} characters: {search}" for entries in (words, hoses) for key, entry in entries.items() for search in entry.get("shops", []) if len(search) > LONGEST]
faults += [f"{key}: sure is {size['sure']!r}" for key, hose in hoses.items() for size in hose.values() if isinstance(size, dict) and size["sure"] not in SURE]
if faults:
    sys.exit("\n".join(faults))
