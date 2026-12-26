"""Put the electrical circuits on the website.

Usage: python tools/circuits.py

Run docs/circuits/check.py first. Writes circuits/ for the website: circuits.json, and the pages and diagrams in
docs/circuits/sources that it names.
"""
import json
import shutil
from pathlib import Path

from PIL import Image

from places import PUBLISHED

root = Path(__file__).resolve().parent.parent
source, target = root / "docs/circuits", PUBLISHED / "circuits"

circuits = json.loads((source / "circuits.json").read_text())
shutil.rmtree(target, ignore_errors=True)
target.mkdir()
(target / "circuits.json").write_text(json.dumps(circuits, ensure_ascii=False))
sheets = sorted((source / "sources").glob("*.jpg"))
for sheet in sheets:
    Image.open(sheet).convert("RGB").save(target / f"{sheet.stem}.webp", quality=80)
print(f"{len(circuits['circuits'])} circuits, {len(sheets)} pages")
