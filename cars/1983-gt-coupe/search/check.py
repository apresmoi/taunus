"""Check parts.json against the clickable model nodes and catalogue tables."""

import json
import sys
import re
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "tools"))
from places import PUBLISHED


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parts = read_json(HERE / "parts.json")["parts"]
    models = read_json(PUBLISHED / "models/models.json")["parts"]
    catalogue = set()
    for path in (ROOT.parents[1] / "docs/catalogue/data").glob("p*.json"):
        page = read_json(path)
        catalogue.update((page["page"], row["fig"], row["number"]) for row in page["rows"])

    errors = []
    wildcard_keys = {}
    for key, part in parts.items():
        if "*" in key:
            wildcard_keys[key] = re.compile(re.escape(key).replace(r"\*", ".*"))
        shops = part.get("shops", [])
        if not 1 <= len(shops) <= 4 or any(not s.strip() or len(s) > 60 for s in shops):
            errors.append(f"{key}: expected 1–4 shop searches, each 1–60 characters")
        if len(set(shops)) != len(shops):
            errors.append(f"{key}: duplicate shop searches")
        if len(part.get("web", [])) > 3 or any(not s.strip() for s in part.get("web", [])):
            errors.append(f"{key}: expected at most 3 nonempty web searches")
        for reference in part.get("numbers", []):
            number = reference["number"]
            citation = (reference["page"], reference["fig"], number)
            if not number or "?" in number or citation not in catalogue:
                errors.append(f"{key}: catalogue number or citation unresolved {citation}")

    used = Counter()
    for model in models:
        node = model["node"]
        exact = next((name for name in (f"{model['group']}:{node}", node) if name in parts), None)
        if exact:
            used[exact] += 1
            continue
        matches = [key for key, pattern in wildcard_keys.items() if pattern.fullmatch(node)]
        matches.sort(key=len, reverse=True)
        if not matches:
            errors.append(f"{model['group']}/{node}: missing search entry")
        elif len(matches) > 1 and len(matches[0]) == len(matches[1]):
            errors.append(f"{model['group']}/{node}: tied patterns {matches[:2]}")
        else:
            used[matches[0]] += 1
    for key in sorted(parts.keys() - used.keys()):
        errors.append(f"{key}: never selected by a model node")

    if errors:
        raise SystemExit("\n".join(errors))
    numbered = sum(count for key, count in used.items() if parts[key].get("numbers"))
    print(f"{len(models)} nodes covered by {len(parts)} entries; {numbered} nodes with Ford numbers")


if __name__ == "__main__":
    main()
