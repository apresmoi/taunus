"""Check the repair data and publish it with python3 tools/specs.py."""
import json
import re

from places import DOCS, ROOT

CAR = ROOT / "cars/1983-gt-coupe"
SOURCE = re.compile(r"(?:owner's manual|manual|catalogue) [1-9][0-9]*")


# Keep equipment and dates as printed, even when a version narrows the choice.
CONDITIONS = {
    **dict.fromkeys(("", "Galileo", "Solex", "points distributor", "points ignition",
                     "standard axle", "two-piece shaft", "up to 2 people", "up to 5 people"), {}),
    "1974–75": dict(until=1975),
    "1974–June 1975": dict(until=1975),
    "1974–80": dict(until=1980),
    "1974–80 Motorcraft kit": dict(until=1980),
    "1974–80 four gears": dict(until=1980, gearbox="four"),
    "1974–81": dict(until=1981),
    "1978–81 factory A/C": dict(since=1978, until=1981),
    "1981 onwards": dict(since=1981),
    "1981 onwards without power steering": dict(since=1981),
    "1981 to March 1983": dict(since=1981, until=1983),
    "1981–85": dict(since=1981),
    "1981–85 four gears": dict(since=1981, gearbox="four"),
    "1982 onwards": dict(since=1982),
    "1982 onwards with power steering": dict(since=1982),
    "1983 onwards": dict(since=1983),
    "2.0": dict(engines=["2.0"]),
    "2.0 1974–80": dict(engines=["2.0"], until=1980),
    "2.0 1981–85": dict(engines=["2.0"], since=1981),
    "2.0 and 2.3": dict(engines=["2.0", "2.3"]),
    "2.3": dict(engines=["2.3"]),
    "2.3 1974–81": dict(engines=["2.3"], until=1981),
    "2.3 SP": dict(engines=["2.3 SP"]),
    "2.3 and SP": dict(engines=["2.3", "2.3 SP"]),
    "2.3 from 1982": dict(engines=["2.3"], since=1982),
    "SP 1979–81": dict(engines=["2.3 SP"], since=1979, until=1981),
    "SP from 1982": dict(engines=["2.3 SP"], since=1982),
    "early 2.0": dict(engines=["2.0"], until=1980),
    "early 2.3": dict(engines=["2.3"], until=1980),
    "C-3": dict(gearbox="automatic"),
    "automatic": dict(gearbox="automatic"),
    "GT": dict(models=["GT", "GT SP"]),
    "L": dict(models=["L"]),
    "L and Ghia": dict(models=["L", "Ghia"]),
    "Ghia": dict(models=["Ghia"]),
    "Ghia and GT": dict(models=["Ghia", "GT"]),
    "GT SP": dict(models=["GT SP"]),
}
GEARBOX = {"four": "four", "auto": "automatic", "clutch": "manual",
           "clutch-bolts": "manual", "clutch-service": "manual"}


def applicability(key, line):
    label = line.get("for", "")
    what = line["what"]
    if key in ("power", "torque", "ratio", "coolant", "petrol", "tyres", "weight"):
        if what not in CONDITIONS or not ("engines" in CONDITIONS[what] or "models" in CONDITIONS[what]):
            raise ValueError(f"{key}: unknown variant {what}")
    else:
        if re.match(r"^\d+\.\d+($| )", what):
            raise ValueError(f"{key}: check engine {what}")
        what = ""
    if label not in CONDITIONS:
        raise ValueError(f"{key}: unknown condition {label}")
    result = {**CONDITIONS[label], **CONDITIONS[what]}
    if key in ("coolant", "towing", "vacuum") and result.get("engines") == ["2.3"]:
        result.update(CONDITIONS["2.3 and SP"])
    if key == "weight" and what == "GT":
        result["models"] = ["GT"]
    if key in GEARBOX:
        result["gearbox"] = GEARBOX[key]
    if key == "axle":
        result["since"] = 1981
    if key == "timing" and label != "1974–80":
        result.update(since=1981, gearbox={"Manual": "manual", "Automatic": "automatic"}[line["what"].split()[0]])
    return result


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
                if fits := applicability(key, line):
                    line["fits"] = fits
                if not SOURCE.fullmatch(line["source"]):
                    raise ValueError(f"{key}: bad source {line['source']}")


if __name__ == "__main__":
    data = json.loads((DOCS / "specs.json").read_text())
    check(data)
    target = ROOT / "web/public/specs.json"
    target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(data['specs'])} entries in {target}")
