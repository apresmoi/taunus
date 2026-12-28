"""Check the repair data and publish it with python3 tools/specs.py."""
import json
import re

from places import DOCS, ROOT

CAR = ROOT / "cars/1983-gt-coupe"
SOURCE = re.compile(r"(?:owner's manual|manual|catalogue) [1-9][0-9]*")


def part_ids():
    ids = set()
    for name in ("engine", "chassis", "body"):
        guide = json.loads((CAR / "guide" / f"{name}.json").read_text())
        ids.update(part["id"] for part in guide["parts"])
    for path in (CAR / "models").glob("*/*.json"):
        model = json.loads(path.read_text())
        if isinstance(model, dict):
            for nodes in (model.get("parts"), model.get("nodes"), model.get("motion", {}).get("nodes")):
                if isinstance(nodes, dict):
                    ids.update(nodes)
    return ids


def required(row, fields, where):
    for field in fields:
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError(f"{where}: missing {field}")


def check(data):
    parts = part_ids()
    groups = set()
    seen = set()
    for kind in ("groups", "specs"):
        for row in data[kind]:
            required(row, ("id", "name", "es"), kind)
            key = row["id"]
            if key in seen:
                raise ValueError(f"Duplicate id {key}")
            seen.add(key)
            if kind == "groups":
                groups.add(key)
                continue
            if row.get("group") not in groups:
                raise ValueError(f"{key}: unknown group")
            if "part" in row and row["part"] not in parts:
                raise ValueError(f"{key}: unknown part {row['part']}")
            if not row.get("lines"):
                raise ValueError(f"{key}: no lines")
            for line in row["lines"]:
                required(line, ("what", "value", "source"), key)
                if not SOURCE.fullmatch(line["source"]):
                    raise ValueError(f"{key}: bad source {line['source']}")


if __name__ == "__main__":
    data = json.loads((DOCS / "specs.json").read_text())
    check(data)
    target = ROOT / "web/public/specs.json"
    target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(data['specs'])} entries in {target}")
