"""Check extracted pages against the format. Usage: python3 docs/check.py catalogue|manual|owner [first last]"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).parent / sys.argv[1]
book = "catalogue" if sys.argv[1] == "catalogue" else "manual"  # the owner's manual has the format of the other one
pages = sorted(int(p.stem[1:]) for p in (root / "pages").glob("p*.jpg"))
first, last = (int(v) for v in sys.argv[2:4]) if len(sys.argv) > 3 else (pages[0], pages[-1])
NEEDED = {
    "catalogue": {"page": int, "kind": str, "group": str, "title": str, "title_en": str, "sheet": str, "revision": str, "callouts": list, "rows": list, "unclear": list},
    "manual": {"page": int, "printed_page": str, "kind": str, "chapter_en": str, "headings": list, "summary_en": str, "steps": list, "faults": list, "specs": list, "figures": list, "parts": list, "unclear": list},
}[book]
KINDS = {"catalogue": {"drawing", "table", "index", "text", "divider", "blank"}, "manual": {"text", "figure", "table", "divider", "blank"}}[book]
ROW = ("fig", "part", "part_en", "variant", "variant_en", "number", "not_supplied", "model", "qty", "years")
NUMBER = re.compile(r"[A-Z0-9?]+(-[A-Z0-9?]+)*")
problems, missing, counts = [], [], {}


def bad(page, text):
    problems.append(f"p{page:03d}: {text}")


for page in (p for p in pages if first <= p <= last):
    file = root / "data" / f"p{page:03d}.json"
    if not file.exists():
        missing.append(page)
        continue
    try:
        data = json.loads(file.read_text())
    except ValueError as error:
        bad(page, f"not valid JSON: {error}")
        continue
    for key, kind in NEEDED.items():
        if not isinstance(data.get(key), kind):
            bad(page, f'"{key}" is missing or not a {kind.__name__}')
    if data.get("page") != page:
        bad(page, "wrong page number inside")
    if data.get("kind") not in KINDS:
        bad(page, f'unknown kind {data.get("kind")!r}')
    counts[data.get("kind")] = counts.get(data.get("kind"), 0) + 1
    if book == "catalogue":
        if data.get("kind") == "drawing" and not data.get("callouts"):
            bad(page, "a drawing without callouts")
        if data.get("kind") == "table" and not data.get("rows"):
            bad(page, "a table without rows")
        for c in data.get("callouts") or []:
            if not (isinstance(c.get("n"), str) and all(isinstance(c.get(k), (int, float)) and 0 <= c[k] <= 1 for k in "xy")):
                bad(page, f"callout {c}")
        for i, row in enumerate(data.get("rows") or [], 1):
            if any(key not in row for key in ROW):
                bad(page, f"row {i} lacks {[k for k in ROW if k not in row]}")
            elif row["number"] and not NUMBER.fullmatch(row["number"]):
                bad(page, f'row {i}: odd part number {row["number"]!r}')
            elif "?" in row["number"] and not data.get("unclear"):
                bad(page, f"row {i}: a ? without a note in unclear")
    else:
        for figure in data.get("figures") or []:
            box = figure.get("box")
            if not (isinstance(box, list) and len(box) == 4 and all(0 <= v <= 1 for v in box) and box[0] < box[2] and box[1] < box[3]):
                bad(page, f'figure {figure.get("number")}: box {box}')

print(f"{sum(counts.values())} pages done, {len(missing)} missing", counts)
if missing:
    print("missing:", missing[:60], "…" if len(missing) > 60 else "")
print(f"{len(problems)} problems")
print("\n".join(problems[:60]))
sys.exit(bool(problems or missing))
