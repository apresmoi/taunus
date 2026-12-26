#!/usr/bin/env python3
"""Validate the tuning programme and its links to the diagnosis guide."""

import json
import math
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[2] / "docs"
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PAGE = re.compile(r"(manual|owner's manual|catalogue) ([1-9][0-9]*)")
STATES = set("""
off off-cold off-cool off-warm off-and-cranking warm-cranking cold-start-idle
cold-to-warm cold-to-warm-and-hot-restart off-cold-and-idle off-cold-and-warm-idle
off-cold-and-road-warm cranking-and-warm-2000 warm-idle warm-2000 warm-idle-and-2000
warm-varied-rpm road-warm
""".split())
PRIORITIES = set("""
use-existing buy-first borrow-or-buy borrow-or-shop buy-after-baseline later
""".split())
STOCK = {"in-stock", "out-of-stock", "listed", "reference"}


def reject(path, message):
    raise ValueError(f"{path}: {message}")


def load(path):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                reject(path.name, f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    def reject_constant(value):
        reject(path.name, f"invalid JSON constant {value}")

    return json.loads(path.read_text(encoding="utf-8"),
                      object_pairs_hook=unique_keys, parse_constant=reject_constant)


def fields(record, required, path, optional=None):
    if type(record) is not dict:
        reject(path, "expected an object")
    optional = optional or {}
    missing = required.keys() - record.keys()
    unknown = record.keys() - required.keys() - optional.keys()
    if missing or unknown:
        reject(path, f"missing {sorted(missing)}, unknown {sorted(unknown)}")
    for name, expected in (required | optional).items():
        if name in record and type(record[name]) is not expected:
            reject(f"{path}.{name}", f"expected {expected.__name__}")


def array(items, path, *, allow_empty=False):
    if type(items) is not list or (not items and not allow_empty):
        reject(path, "expected an array" if allow_empty else "expected a non-empty array")


def strings(items, path, *, allow_empty=False):
    array(items, path, allow_empty=allow_empty)
    for index, item in enumerate(items):
        if type(item) is not str or not item.strip():
            reject(f"{path}[{index}]", "expected a non-empty string")


def get_id(value, path):
    if type(value) is not str or not ID.fullmatch(value):
        reject(path, f"invalid id {value!r}")
    return value


def observe_id(record, seen, path):
    identifier = get_id(record.get("id"), path)
    if identifier in seen:
        reject(path, f"duplicate id {identifier!r}")
    seen.add(identifier)
    return identifier


def links(items, permitted, path, *, allow_empty=True):
    strings(items, path, allow_empty=allow_empty)
    if len(set(items)) != len(items):
        reject(path, "duplicate references")
    unknown = set(items) - permitted
    if unknown:
        reject(path, f"unknown references {sorted(unknown)}")


def https(value, path):
    if type(value) is not str or any(char.isspace() for char in value):
        reject(path, "expected an HTTPS url")
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username:
        reject(path, "expected an HTTPS url")


def source(value, path):
    if type(value) is not str:
        reject(path, "expected a source string")
    if value in {"general", "photos", "noises"}:
        return
    match = PAGE.fullmatch(value)
    if match:
        section, page = match.groups()
        if section == "owner's manual":
            section = "owner"
        if not (DOCS / section / "pages" / f"p{int(page):03}.jpg").is_file():
            reject(path, f"missing scan for {value!r}")
        return
    https(value, path)


def sources(items, path):
    strings(items, path)
    for index, item in enumerate(items):
        source(item, f"{path}[{index}]")


def limits(items, path, *, numeric=True):
    array(items, path)
    for index, limit in enumerate(items):
        item = f"{path}[{index}]"
        if type(limit) is not dict:
            reject(item, "expected a limit object")
        bounds = set(limit) - {"label", "source"}
        if {"label", "source"} - limit.keys() or bounds - {"min", "max", "target"}:
            reject(item, "expected label, source and optional min/max or target")
        strings([limit["label"]], f"{item}.label")
        source(limit["source"], f"{item}.source")
        if bounds and not numeric:
            reject(item, "choice limits cannot have numeric bounds")
        for key in bounds:
            value = limit[key]
            if type(value) not in {int, float} or not math.isfinite(value):
                reject(f"{item}.{key}", "expected a finite number")
        if "target" in bounds and len(bounds) > 1:
            reject(item, "use target or bounds")
        if {"min", "max"} <= bounds and limit["min"] > limit["max"]:
            reject(item, "min exceeds max")
        # A range followed by "or less" or "or higher" describes a one-sided test.
        band = re.search(r"(\d+(?:\.\d+)?)–(\d+(?:\.\d+)?)", limit["label"])
        if numeric and band and not re.search(r"or (less|higher)", limit["label"][band.end():]):
            if (limit.get("min"), limit.get("max")) != tuple(map(float, band.groups())):
                reject(item, "min and max must match the range in the label")


def check_readings(items, path):
    array(items, path)
    seen = set()
    for index, item in enumerate(items):
        place = f"{path}[{index}]"
        fields(item, dict(id=str, name=str, type=str, unit=str, scope=str, limits=list),
               place, dict(options=list))
        identifier = observe_id(item, seen, place)
        if item["scope"] not in {"single", "cylinder", "barrel"}:
            reject(place, "invalid reading scope")
        strings([item["name"]], f"{place}.name")
        if item["type"] == "choice":
            if item["unit"] != "":
                reject(place, "choice unit must be empty")
            array(item.get("options"), f"{place}.options")
            options = set()
            for option in item["options"]:
                fields(option, dict(id=str, label=str), f"{place}.options")
                observe_id(option, options, f"{place}.options")
                strings([option["label"]], f"{place}.options.label")
        elif item["type"] == "number":
            if not item["unit"].strip() or "options" in item:
                reject(place, "number readings need a unit and cannot have options")
        else:
            reject(place, f"{identifier!r} has an invalid reading type")
        limits(item["limits"], f"{place}.limits", numeric=item["type"] == "number")


def guide_ids():
    parts, problems = set(), set()
    for filename in ("body.json", "chassis.json", "engine.json"):
        guide = load(HERE.parent / "guide" / filename)
        parts.update(item["id"] for item in guide["parts"])
        problems.update(item["id"] for item in guide["problems"])
    return parts, problems


def finding_ids():
    return {item["id"] for file in (HERE.parent / "inspection").glob("*.json") for item in load(file)["findings"]}


def check_program(program, tool_ids):
    root = "program.json"
    fields(program, dict(version=int, title=str, intro=list, stages=list, mixture=dict), root)
    if program["version"] != 1:
        reject(root, "unsupported version")
    strings([program["title"]], f"{root}.title")
    strings(program["intro"], f"{root}.intro")
    array(program["stages"], f"{root}.stages")
    parts, problems = guide_ids()
    findings = finding_ids()
    stage_ids, step_ids = set(), set()
    by_step = {}
    for stage in program["stages"]:
        fields(stage, dict(id=str, title=str, steps=list), root)
        stage_id = observe_id(stage, stage_ids, f"{root}.stages")
        strings([stage["title"]], f"{stage_id}.title")
        array(stage["steps"], f"{stage_id}.steps")
        for item in stage["steps"]:
            fields(item, dict(id=str, title=str, why=str, engineState=str, tools=list,
                              withVacuumGaugeOnly=bool, optional=bool, requires=list,
                              instructions=list, care=str, readings=list, outcomes=list,
                              sources=list), stage_id, dict(finding=str))
            place = f"{stage_id}.{item['id']}"
            links(item["requires"], step_ids, f"{place}.requires")
            step_id = observe_id(item, step_ids, place)
            by_step[step_id] = item
            strings([item["title"], item["why"]], place)
            if "finding" in item:
                links([item["finding"]], findings, f"{place}.finding")
            if item["engineState"] not in STATES:
                reject(place, "unknown engineState")
            links(item["tools"], tool_ids, f"{place}.tools", allow_empty=False)
            if item["withVacuumGaugeOnly"] and set(item["tools"]) - {"basic", "vacuum-gauge"}:
                reject(place, "specialist tool needed for a vacuum-gauge-only step")
            strings(item["instructions"], f"{place}.instructions")
            sources(item["sources"], f"{place}.sources")
            check_readings(item["readings"], f"{place}.readings")
            array(item["outcomes"], f"{place}.outcomes")
            outcome_ids = set()
            for outcome in item["outcomes"]:
                opath = f"{place}.outcomes"
                fields(outcome, dict(id=str, when=str, means=str, next=str,
                                     parts=list, problems=list, stop=bool), opath)
                outcome_id = observe_id(outcome, outcome_ids, opath)
                strings([outcome["when"], outcome["means"], outcome["next"]], opath)
                links(outcome["parts"], parts, f"{opath}.{outcome_id}.parts")
                links(outcome["problems"], problems, f"{opath}.{outcome_id}.problems")
    check_mixture(program["mixture"], by_step)
    return by_step


def check_mixture(mixture, by_step):
    path = "program.json.mixture"
    fields(mixture, dict(title=str, notes=list, table=list, jetSizing=dict), path)
    strings([mixture["title"]], f"{path}.title")
    array(mixture["notes"], f"{path}.notes")
    for note in mixture["notes"]:
        fields(note, dict(text=str, sources=list), f"{path}.notes")
        strings([note["text"]], f"{path}.notes.text")
        sources(note["sources"], f"{path}.notes.sources")
    array(mixture["table"], f"{path}.table")
    row_ids = set()
    for row in mixture["table"]:
        fields(row, dict(id=str, speed=str, load=str, circuit=str, limits=list, check=str),
               f"{path}.table")
        identifier = observe_id(row, row_ids, f"{path}.table")
        strings([row["speed"], row["load"], row["circuit"], row["check"]], f"{path}.{identifier}")
        limits(row["limits"], f"{path}.{identifier}.limits")
    jet = mixture["jetSizing"]
    fields(jet, dict(title=str, instructions=list, source=str), f"{path}.jetSizing")
    strings([jet["title"]], f"{path}.jetSizing.title")
    strings(jet["instructions"], f"{path}.jetSizing.instructions")
    source(jet["source"], f"{path}.jetSizing.source")
    windows = [reading for reading in by_step.get("road-test", {}).get("readings", [])
               if reading["id"] == "window"]
    if len(windows) != 1 or {option["id"] for option in windows[0].get("options", [])} != row_ids:
        reject(path, "table ids must match the road-test window choices")
    road = [r for r in by_step["road-test"]["readings"] if r["id"] == "lambda"]
    if len(road) != 1 or len(road[0]["limits"]) != len(mixture["table"]):
        reject(path, "expected one road-test lambda limit per window")
    for limit, row in zip(road[0]["limits"], mixture["table"]):
        if not limit["label"].startswith(row["id"] + " — ") or any(
                limit.get(key) != row["limits"][0].get(key) for key in ("min", "max", "target")):
            reject(path, f"road-test lambda limit must match {row['id']}")


def check_tools(catalogue):
    path = "tools.json"
    fields(catalogue, dict(version=int, checkedOn=str, currency=str, notes=list, tools=list), path)
    if catalogue["version"] != 1 or catalogue["currency"] != "ARS":
        reject(path, "expected version 1 and ARS")
    checked = catalogue["checkedOn"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
        reject(path, "expected a YYYY-MM-DD checkedOn date")
    date.fromisoformat(checked)
    strings(catalogue["notes"], f"{path}.notes")
    array(catalogue["tools"], f"{path}.tools")
    tool_ids = set()
    for tool in catalogue["tools"]:
        fields(tool, dict(id=str, name=str, es=str, priority=str, spec=str, avoid=str,
                          value=str, offers=list, unlocks=list), path)
        identifier = observe_id(tool, tool_ids, f"{path}.tools")
        place = f"{path}.{identifier}"
        strings([tool[key] for key in ("name", "es", "spec", "avoid", "value")], place)
        if tool["priority"] not in PRIORITIES:
            reject(place, "unknown priority")
        for offer in tool["offers"]:
            expected = dict(shop=str, name=str, url=str, stock=str, note=str)
            if type(offer) is not dict or set(offer) != expected.keys() | {"priceArs", "transferArs"}:
                reject(place, "invalid offer fields")
            fields({key: offer[key] for key in expected}, expected, f"{place}.offers")
            strings([offer[key] for key in ("shop", "name", "note")], f"{place}.offers")
            https(offer["url"], f"{place}.offers.url")
            if offer["stock"] not in STOCK:
                reject(place, "invalid offer stock status")
            for key in ("priceArs", "transferArs"):
                price = offer[key]
                if price is not None and (type(price) is not int or price <= 0):
                    reject(place, f"{key} must be a positive whole peso amount or null")
    return tool_ids


def main():
    catalogue = load(HERE / "tools.json")
    tool_ids = check_tools(catalogue)
    program = load(HERE / "program.json")
    by_step = check_program(program, tool_ids)
    for tool in catalogue["tools"]:
        path = f"tools.json.{tool['id']}.unlocks"
        links(tool["unlocks"], by_step.keys(), path)
        expected = [key for key, item in by_step.items() if tool["id"] in item["tools"]]
        if tool["unlocks"] != expected:
            reject(path, "must match the program order and tool uses")
    print(f"OK: {len(program['stages'])} stages, {len(by_step)} steps, {len(tool_ids)} tools")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"Tuning data invalid: {error}", file=sys.stderr)
        sys.exit(1)
