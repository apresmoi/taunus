"""Put the parts that shops sell for this car on the website.

Usage: python tools/shop.py, after tools/book.py when the catalogue has changed

Reads docs/shop/*.json, laid out as in docs/shop/FORMAT.md, and writes shop/ for the website:

  shop.json   every part with a place in the guide or in Ford's catalogue
  *.webp      a photo of each, where the shop has one
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

from places import PRIVATE, PUBLISHED

root = Path(__file__).resolve().parent.parent
docs, published = root / "docs", PUBLISHED / "shop"
target = published.with_name("shop.new")  # takes its place at the end, so that a failure leaves the site as it was
SIDE = 640  # longest side of a photo, in pixels
FITS = ["certain", "likely", "ask"]


guide = {part["id"] for file in (docs / "guide").glob("*.json") for part in json.loads(file.read_text())["parts"]}
book = json.loads((PRIVATE / "books/parts.json").read_text())
figures = {page: {part["figure"] for part in section["parts"]} for section in book["sections"] for page in section["drawings"]}
wares, faults = [], []
for file in sorted((docs / "shop").glob("*.json")):
    for part in json.loads(file.read_text())["parts"]:
        parts, places = part.get("for", []), part.get("catalogue", [])
        if not parts and not places:
            continue
        where = f"{file.name} {part['code']}"
        faults += [f"{where}: the guide has no {name}" for name in parts if name not in guide]
        faults += [f"{where}: no {place['fig']} on page {place['page']}" for place in places if place["fig"] not in figures.get(place["page"], ())]
        if part["fits"] not in FITS:
            faults.append(f"{where}: fits is {part['fits']!r}")
        wares.append(part)
if faults:
    sys.exit("\n".join(faults))

shutil.rmtree(target, ignore_errors=True)
target.mkdir(parents=True)
entries = []
for ware in sorted(wares, key=lambda ware: (FITS.index(ware["fits"]), not ware["photos"])):
    entry = {
        "code": ware["code"],
        "maker": ware["maker"] or "",
        "name": ware["name_en"],
        "fits": ware["fits"],
        "why": ware["why"],
        "sizes": ware["sizes"],
        "shop": ware["shop"],
        "url": ware["url"],
        "seen": ware["seen"],
        "for": ware.get("for", []),
        "places": [f"{place['page']}/{place['fig']}" for place in ware.get("catalogue", [])],
    }
    if ware["photos"]:
        entry["photo"] = f"{re.sub(r'[^A-Za-z0-9]+', '-', ware['code'])}.webp"
        photo = Image.open(docs / "shop/photos" / ware["photos"][0]).convert("RGB")
        photo.thumbnail((SIDE, SIDE), Image.LANCZOS)
        photo.save(target / entry["photo"], quality=75)
    entries.append(entry)
(target / "shop.json").write_text(json.dumps(entries, ensure_ascii=False))
size = sum(file.stat().st_size for file in target.iterdir()) / 1e6
print(f"{len(entries)} parts, {sum('photo' in entry for entry in entries)} with a photo - {size:.1f} MB")
shutil.rmtree(published, ignore_errors=True)
target.rename(published)
