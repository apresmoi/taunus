"""Put the diagnosis guide on the website: problems, checks and parts, and on the owner's computer what is known about the car itself.

Usage: python tools/guide.py

Reads cars/<id>/guide/*.json, which hold for any Taunus. Writes guide/guide.json for the website, laid out as in
cars/<id>/guide/FORMAT.md.

Where there is a folder cars/<id>/mine it also reads the inspection and the remarks in there, and writes private/guide/.
Run tools/spots.py first when the inspection has changed.

  mine.json      what the photos and recordings of the owner's car showed, and the remarks beside the texts of the guide
  findings/      close-ups of what the inspection of the photos found, and drawings of what the recordings show
"""
import json
import shutil
import sys

from closeup import close_up
from places import HERE, MINE, MODELS, PRIVATE, PUBLISHED

sys.path.insert(0, str(MODELS))
from frame import scan_to_car  # noqa: E402


def replaced(folder, write):
    """Writes a folder beside the old one and puts it in its place at the end, so that a failure leaves the site as it was."""
    target = folder.with_name(f"{folder.name}.new")
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    write(target)
    size = sum(file.stat().st_size for file in target.rglob("*") if file.is_file()) / 1e6
    shutil.rmtree(folder, ignore_errors=True)
    target.rename(folder)
    return f"{size:.1f} MB"


guide = {"note": "", "parts": [], "problems": []}
if (HERE / "guide/note.txt").exists():  # something the reader should know about the state of the guide
    guide["note"] = (HERE / "guide/note.txt").read_text().strip()
for name in ("engine", "chassis", "body"):
    file = HERE / f"guide/{name}.json"
    if file.exists():
        part_of_guide = json.loads(file.read_text())
        guide["parts"] += part_of_guide["parts"]
        guide["problems"] += part_of_guide["problems"]
if (HERE / "guide/removal.json").exists():  # what has to come off first
    removals = {entry.pop("id"): entry for entry in json.loads((HERE / "guide/removal.json").read_text())["parts"]}
    guide["parts"] = [{**part, **({"removal": removals[part["id"]]} if part["id"] in removals else {})} for part in guide["parts"]]

scan = PRIVATE / "scan/parts.json"
marked = {entry["name"]: entry["label"] for entry in json.loads(scan.read_text())} if scan.exists() else {}
for part in guide["parts"]:
    spot = part.pop("spot", None) or marked.get(part["name"])
    part.pop("photo", None)
    if spot:
        part["place"] = scan_to_car([spot])[0].round(3).tolist()
size = replaced(PUBLISHED / "guide", lambda folder: (folder / "guide.json").write_text(json.dumps(guide, ensure_ascii=False)))
print(", ".join(f"{len(guide[k])} {k}" for k in ("parts", "problems")), f"- {size}")

if not MINE.exists():
    sys.exit()
mine = {"findings": [], "notes": json.loads((MINE / "notes.json").read_text())}
for file in sorted((MINE / "inspection").glob("*.json")):
    inspection = json.loads(file.read_text())
    if inspection.get("checked"):  # someone else has compared every finding with the photos
        mine["findings"] += inspection["findings"]
    else:
        print(f"{file.name}: left out, because nobody has checked it yet")


def write_mine(folder):
    (folder / "findings").mkdir()
    for finding in mine["findings"]:
        if finding.get("from") == "recordings":
            finding["picture"] = f"{finding['id']}.svg"  # drawn by mine/noise/dec26/pictures.py
            shutil.copy(MINE / "inspection/recordings" / finding["picture"], folder / "findings")
            continue
        finding["picture"] = f"{finding['id']}.webp"
        close_up(finding["photos"][0]).save(folder / "findings" / finding["picture"], quality=80)
    (folder / "mine.json").write_text(json.dumps(mine, ensure_ascii=False))


size = replaced(PRIVATE / "guide", write_mine)
print(f"{len(mine['findings'])} findings and the remarks about the owner's car - {size}")
