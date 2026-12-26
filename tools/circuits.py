"""Put the electrical circuits on the website.

Usage: python tools/circuits.py

Run cars/<id>/circuits/check.py first. Writes circuits/ for the website: circuits.json, and the pages and diagrams in
cars/<id>/circuits/sources that it names.
"""
import json
import shutil

from PIL import Image

from places import HERE, PUBLISHED

source, target = HERE / "circuits", PUBLISHED / "circuits"

circuits = json.loads((source / "circuits.json").read_text())
shutil.rmtree(target, ignore_errors=True)
target.mkdir()
(target / "circuits.json").write_text(json.dumps(circuits, ensure_ascii=False))
sheets = sorted((source / "sources").glob("*.jpg"))
for sheet in sheets:
    Image.open(sheet).convert("RGB").save(target / f"{sheet.stem}.webp", quality=80)
print(f"{len(circuits['circuits'])} circuits, {len(sheets)} pages")
