"""Put the diagnosis guide on the website: problems, checks, parts and what the photos and recordings showed.

Usage: python tools/guide.py

Reads docs/guide/*.json and docs/inspection/*.json. Run tools/spots.py first when the inspection has
changed. Writes guide/ for the website:

  guide.json     everything in one file, laid out as in docs/guide/FORMAT.md
  findings/      close-ups of what the inspection of the photos found, and drawings of what the recordings show
"""
import json
import shutil
import sys
from pathlib import Path

from closeup import close_up
from places import PRIVATE, PUBLISHED

project = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project / "models"))
from frame import scan_to_car  # noqa: E402

docs, published = project / "docs", PUBLISHED / "guide"
target = published.with_name("guide.new")  # takes its place at the end, so that a failure leaves the site as it was

guide = {"note": "", "parts": [], "problems": [], "findings": []}
if (docs / "guide/note.txt").exists():  # something the reader should know about the state of the guide
    guide["note"] = (docs / "guide/note.txt").read_text().strip()
for file in [docs / f"guide/{name}.json" for name in ("engine", "chassis", "body")]:
    if not file.exists():
        continue
    part_of_guide = json.loads(file.read_text())
    guide["parts"] += part_of_guide["parts"]
    guide["problems"] += part_of_guide["problems"]
for file in sorted((docs / "inspection").glob("*.json")):
    inspection = json.loads(file.read_text())
    if inspection.get("checked"):  # someone else has compared every finding with the photos
        guide["findings"] += inspection["findings"]
    else:
        print(f"{file.name}: left out, because nobody has checked it yet")

shutil.rmtree(target, ignore_errors=True)
(target / "findings").mkdir(parents=True)

marked = {entry["name"]: entry["label"] for entry in json.loads((PRIVATE / "scan/parts.json").read_text())}
for part in guide["parts"]:
    spot = part.get("spot") or marked.get(part["name"])
    if spot:
        part["place"] = scan_to_car([spot])[0].round(3).tolist()

for finding in guide["findings"]:
    if finding.get("from") == "recordings":
        finding["picture"] = f"{finding['id']}.svg"  # drawn by tools/noise/dec26/pictures.py
        shutil.copy(docs / "inspection/recordings" / finding["picture"], target / "findings")
        continue
    finding["picture"] = f"{finding['id']}.webp"
    close_up(finding["photos"][0]).save(target / "findings" / finding["picture"], quality=80)

(target / "guide.json").write_text(json.dumps(guide, ensure_ascii=False))
size = sum(f.stat().st_size for f in target.rglob("*") if f.is_file()) / 1e6
print(", ".join(f"{len(guide[k])} {k}" for k in ("parts", "problems", "findings")), f"- {size:.1f} MB")
shutil.rmtree(published, ignore_errors=True)
target.rename(published)
