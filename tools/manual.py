"""Make one of the website's manuals from the scanned book: the workshop manual "Automóviles Ford Taunus 2000 y
2300 c.c.", or Ford's own manual for the owner.

Usage: python3 tools/manual.py manual|owner

Reads docs/manual or docs/owner (docs/manual/FORMAT.md explains their data, and tools/numbers.swift made
numbers.json) and the car (its car.json), and writes for the website:

  books/workshop.json or owner.json   the chapters, and for every page its values, procedures, faults, pictures and
                                      text, as far as they are for this car
  books/workshop/ or owner/           the scans, those of the workshop manual with whiter paper. They are for every car

manual.json and owner.json, next to this script, have what was written by hand: how the website introduces the
book, the chapters and their sections in English, what is different on this car according to the parts catalogue
and the photos, and where the book prints something wrong. The pages after the last chapter are left out.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from places import ABOUT, BOOKS, PRIVATE
from printed import places_of
from wording import british, capital

NAMES = {"manual": "workshop", "owner": "owner"}  # of the books in docs, and on the website
BOOK = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in NAMES else "manual"
NOTHING = {"sideways": [], "unmarked": [], "misnumbered figures": {}, "also": [], "this car": [], "doubts": [], "goes on": {}, "steps": {}}

root = Path(__file__).resolve().parent.parent
manual, scans_folder, listed = root / "docs" / BOOK, BOOKS / NAMES[BOOK], PRIVATE / f"books/{NAMES[BOOK]}.json"
notes = NOTHING | json.loads(Path(__file__).with_name(f"{BOOK}.json").read_text())
car = json.loads(ABOUT.read_text())

QUALITY, IN_COLOUR = 42, 62  # of the WebP pages
PAPER, INK = 214, 24  # what becomes white and black; the back of the page shines through a little above that
CELL = 12  # pixels; the size of the squares in which print is looked for
EDGE = 0.045  # of the page, where only binding holes and shadows are

UNIT_KINDS = {
    "torque": ("kgm", "kgcm", "lb-ft", "lb-in", "Nm"), "length": ("mm", "in"), "pressure": ("kg/cm²", "psi", "kPa"),
    "vacuum": ("mmHg", "inHg"), "weight": ("kg", "lb"),
}
CONVERSIONS = {
    "kgm": (9.80665, "Nm"), "kgcm": (0.0980665, "Nm"), "lb-ft": (1.35582, "Nm"), "lb-in": (0.112985, "Nm"),
    "in": (25.4, "mm"), "psi": (0.0689476, "bar"), "kg/cm²": (0.980665, "bar"), "lb": (0.453592, "kg"), "oz": (28.3495, "g"),
}
NUMBER = r"\d+/\d+|\d+(?:\.\d+)?"


# Values


def dashes(text):
    """"11.5-12.43" with a proper dash. Part numbers and firing orders keep their hyphens."""
    text = re.sub(r"(?<![\w.-])(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)(?![\w-])", r"\1–\2", text)
    return re.sub(r"(?<=[°'\d]) - (?=\d)", " – ", text)


def phrase(value, unit):
    """A value as it is read out: "8.705 max" and "mm" are "at most 8.705 mm"."""
    value, rest = apart(value)
    for sign, words in ((r"(.*) max", "at most "), (r"(.*) min", "at least "), (r"~(.*)", "about ")):
        if found := re.fullmatch(sign, value):
            return words + with_unit(found[1], unit) + rest
    return with_unit(value, unit) + rest


def apart(value):
    """Splits off what stands behind the unit: "15.1 at 3000 rpm", "0.038 per 25.4 mm", "0-25 (5 inHg steps)"."""
    found = re.fullmatch(r"([\d.,?±~ -]+?)( (?:at|per) .*| \([^()]*\))", value)
    return found.groups() if found else (value, "")


def with_unit(value, unit):
    value = dashes(british(value))
    if unit == "mm" and "," in value and "(" in value:  # "0.51 (0.020 in), 0.76 (0.030 in)"
        return re.sub(r"([\d.]+) \(", r"\1 mm (", value)
    if unit.startswith("°") and unit != "°C":
        return value + unit
    return f"{value} {unit}".strip()


def amounts(value, unit):
    """The value and its unit, and the one in brackets: "9.68-12.4 (70-90 lb-ft)" in "mkg" are two."""
    unit = notes["units"].get(unit, unit)
    found = re.fullmatch(r"([^(]+?) \(([^()]+?) (in|mm|mkg|lb-ft)\)", value)
    if found and " per " not in value:
        return [(found[1], unit), (found[2], notes["units"].get(found[3], found[3]))]
    return [(value, unit)]


def number(text):
    above, _, below = text.partition("/")
    return float(above) / float(below) if below else float(text)


def converted(value, unit):
    """The value in the unit of today's tools, or an empty text."""
    if unit not in CONVERSIONS or "?" in value or not re.search(r"\d", value):
        return ""
    factor, target = CONVERSIONS[unit]
    value, rest = apart(value)
    numbers = re.findall(NUMBER, value)
    largest = max(number(text) * factor for text in numbers)
    if target == "mm":  # a thousandth of an inch is as fine as a hundredth of a millimetre
        digits = min(max(max(len(text.partition(".")[2]) for text in numbers) - 1, 1), 2)
    elif target == "bar":
        digits = 2 if largest < 2 else 1
    else:
        digits = 1 if largest < 20 else 0
    return phrase(re.sub(NUMBER, lambda found: f"{number(found[0]) * factor + 1e-9:.{digits}f}", value) + rest, target)


def kind_of(unit):
    return next((kind for kind, units in UNIT_KINDS.items() if unit in units), None)


def values_of(page):
    """The page's values. What it gives in two units, on two lines of the data, becomes one of them."""
    values = []
    for spec in page["specs"]:
        doubt = next((doubt for doubt in notes["doubts"] if applies_to(doubt, page["page"], british(spec["what_en"]), spec["applies_to"])), {})
        if doubt.get("drop"):
            continue
        name = dashes(british(doubt.get("name") or without_remarks(spec["what_en"])))
        parts = amounts(re.sub(r" \(\?\)", "", spec["value"]), spec["unit"])
        if doubt.get("without") == parts[0][1]:
            continue
        read = parts  # what is printed, also if that is wrong
        if instead := doubt.get("instead"):
            found = re.fullmatch(r"(.+?) (kg)", instead)
            parts = [(found[1], found[2])] if found else [(instead, parts[0][1] if re.search(r"\d", instead) else "")]
        before = values[-1] if values else None
        if before and before["engine"] == spec["applies_to"] and same_thing(before["name"], name) and pair(before["amounts"], parts):
            before["amounts"] += parts
            before["read"] += read
            before["name"] = min(before["name"], name, key=len)
            before["doubt"] = before["doubt"] or doubt.get("says", "")
            continue
        says = doubt.get("says") or ("Some characters can't be read" if "?" in spec["value"] else "")
        values.append({"name": name, "amounts": list(parts), "read": list(read), "engine": spec["applies_to"], "doubt": says})
    return values


def without_remarks(name):
    """Names carry remarks about the print, such as "(continued from p. 218)" or "(metric)"."""
    return re.sub(r" \([^()]*\b(?:printed|continue[sd]?|metric|imperial|unclear)\b[^()]*\)", "", name)


def same_thing(one, other):
    plain = [re.sub(r" \([^()]*\)", "", name).lower() for name in (one, other)]
    return plain[0] == plain[1]


def pair(one, other):
    """Whether these are one amount in two units, such as kgm and lb-ft."""
    kinds = {kind_of(unit) for _, unit in one + other}
    units = [unit for _, unit in one + other]
    return len(kinds) == 1 and None not in kinds and len(set(units)) == len(units)


def applies_to(note, page, name, engine):
    return note["page"] == page and note.get("engine", engine) == engine and re.search(note["values"], name, re.I)


def conversion_of(value):
    """In the unit of today's tools, unless the book has it in that already."""
    targets = {CONVERSIONS[unit][1] for _, unit in value["amounts"] if unit in CONVERSIONS}
    if targets & {unit for _, unit in value["amounts"]}:
        return ""
    return next(filter(None, (converted(*amount) for amount in value["amounts"])), "")


def scope(engine):
    """What a value is for, and whether this car has that."""
    if "other cars" in notes:  # the owner's manual is for this car but for a few things
        return notes["other cars"].get(engine, ""), engine not in notes["other cars"]
    engine = british(engine)
    if engine in ("2.0", "2.3"):
        return f"{engine} only", engine == car["engine"]
    return " and ".join(engine.split(", ")), not engine.startswith("Galileo")


def disagreements(page, values):
    """Values whose two units don't mean the same: a mistake of the book or of the extraction."""
    for value in values:
        figures = [(re.findall(NUMBER, text), unit) for text, unit in value["amounts"] if unit in CONVERSIONS or unit in ("mm", "Nm", "kg")]
        metric = [number(numbers[0]) * CONVERSIONS.get(unit, (1,))[0] for numbers, unit in figures if numbers]
        if len(metric) == 2 and max(metric) > 1.1 * min(metric) + 0.02:
            yield f'page {page}: {value["name"]}: {", ".join(phrase(*amount) for amount in value["amounts"])}'


# Procedures


def tasks_of(pages):
    """The procedures of every page. The ones that go on over several pages know where."""
    tasks = {number: [{"name": task["task_en"], "steps": list(task["do_en"])} for task in page["steps"]] for number, page in pages.items()}
    numbers = [number for number in tasks if tasks[number]]
    for number, following in zip(numbers, numbers[1:]):
        last, first = tasks[number][-1], tasks[following][0]
        said = re.search(r"\bcontinue[sd]? on\b|\((?:start|setup)\)", f'{last["name"]} {last["steps"][-1]}') or "continued" in first["name"]
        following = notes["goes on"].get(str(number), following if said else 0)
        if following:
            last["after"], tasks[following][0]["before"] = following, number
    for number, page in tasks.items():
        for task in page:
            task["name"] = british(re.sub(r" \((?:[^()]*\bcontinue[sd]?\b[^()]*|start|setup|Fig[^()]*)\)", "", task["name"]))
            task["steps"] = [tidy_step(step) for step in task["steps"]]
    return tasks


def tidy_step(step):
    for wrong, right in notes["steps"].items():
        step = step.replace(wrong, right)
    step = re.sub(r" \([^()]*\bcontinue[sd]?\b[^()]*\)", "", step)
    return dashes(with_newtons(british(step))).replace("kg/cm2", "kg/cm²").replace(" mkg", " kgm")


def with_newtons(text):
    """Adds the converted value in curly brackets, which the website shows in the colour of all converted values."""

    def add(found):
        if "as printed" in text[found.end() : found.end() + 16] or text[: found.start()].endswith("'"):  # a misprint that is quoted
            return found[0]
        result = converted(found[1].replace(" to ", "-"), notes["units"].get(found[2], found[2]))
        return f"{found[0]} {{{result}}}" if result else found[0]

    return re.sub(r"((?:\d[\d.]*(?:-| to ))?\d[\d.]*) (kgm|mkg|psi|kg/cm2)\b(?: \([\d.\- ]+ (?:lb-ft|psi)\))?", add, text)


# Text


def spanish_text(number):
    """The text that was recognised on a page, without its running title and with whole words."""
    file = manual / f"text/p{number:03d}.txt"
    if not file.exists():
        return ""
    lines = [line for line in file.read_text().splitlines() if not re.match(r"\W*(?:\d+ )?(?:ARNOLD.{0,3}CLARK|FORD TAUNUS \(2 [yY] 2.3 LITROS\))", line)]
    text = re.sub(r"(?<=[a-zñáéíóú])-\n(?=[a-zñáéíóú])|(?<=[A-ZÑ]{2})-\n(?=[A-ZÑ]{2})", "", "\n".join(lines))
    words = [word for word in text.split() if not re.search("[\u0400-\u04ff]", word)]  # blurred print was read as Cyrillic
    return " ".join(words)


# Pictures


def print_area(grey):
    """The part of a page with text or pictures: left, top, right, bottom as shares of it."""
    height, width = grey.shape
    rows, columns = height // CELL, width // CELL
    inked = (grey[: rows * CELL, : columns * CELL] < 120).reshape(rows, CELL, columns, CELL).sum((1, 3)) > 6
    inked[: round(rows * 0.02)] = inked[round(rows * 0.98) :] = False
    inked[:, : round(columns * EDGE)] = inked[:, round(columns * (1 - EDGE)) :] = False
    around = np.zeros_like(inked, int)  # single specks are not print
    for down in (-1, 0, 1):
        for across in (-1, 0, 1):
            around += np.roll(inked, (down, across), (0, 1))
    places = np.argwhere(inked & (around > 2))
    if len(places) < 4:
        return [0, 0, 1, 1]
    (top, left), (bottom, right) = places.min(0) - 2, places.max(0) + 3
    edges = left / columns, top / rows, right / columns, bottom / rows
    return [round(float(min(max(edge, 0), 1)), 3) for edge in edges]


def picture(number):
    """Saves a page for the website. Returns its size and the part of it that is printed."""
    scan, target = manual / f"pages/p{number:03d}.jpg", scans_folder / f"{number}.webp"
    coloured = Image.open(scan).convert("RGB")
    page = coloured.convert("L")
    if number in notes["sideways"]:
        page = page.transpose(Image.ROTATE_270)
    is_cover = number == notes["cover"]  # which is a photo
    area = [0, 0, 1, 1] if is_cover else print_area(np.asarray(page))
    if not target.exists() or target.stat().st_mtime < max(scan.stat().st_mtime, Path(__file__).stat().st_mtime):
        if notes.get("in colour"):
            coloured.save(target, quality=IN_COLOUR, method=6)
        else:
            if not is_cover:
                page = page.point([round(255 * min(max((level - INK) / (PAPER - INK), 0), 1)) for level in range(256)])
            page.save(target, quality=QUALITY, method=6)
    return page.size, area


def box_of(box, number):
    """The place of something on a page as the website shows it: some pages are turned."""
    left, top, right, bottom = box
    return [round(1 - bottom, 3), left, round(1 - top, 3), right] if number in notes["sideways"] else box


# Putting it together


def cars_notes(number):
    """What is different on this car, for a whole page."""
    return [index for index, note in enumerate(notes["this car"]) if note["pages"][0] <= number <= note["pages"][1] and ("values" not in note or note.get("whole page"))]


def note_on(number, name):
    """The same for one value. The more precise note is the later one."""
    found = [index for index, note in enumerate(notes["this car"]) if "values" in note and note["pages"][0] <= number <= note["pages"][1] and re.search(note["values"], name, re.I)]
    return found[-1] if found else None


def also(number, name):
    return " ".join(entry["words"] for entry in notes["also"] if entry["page"] == number and re.search(entry["values"], name, re.I))


def without_nothing(entry):
    """Leaves empty things out of an entry of manual.json."""
    return {key: value for key, value in entry.items() if value not in ("", [], None, False)}


def main():
    pages = {}
    for path in sorted((manual / "data").glob("p*.json")):
        page = json.loads(path.read_text())
        if page["page"] <= notes["last page"]:
            pages[page["page"]] = page
    printed = json.loads((manual / "numbers.json").read_text())
    for folder in (scans_folder, listed.parent):
        folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        pictures = dict(zip(pages, pool.map(picture, pages)))

    tasks, book, counts, wrong = tasks_of(pages), {}, {"values": 0, "procedures": 0, "faults": 0, "pictures": 0, "values marked on their page": 0}, []
    for number, page in pages.items():
        values = values_of(page)
        numbers = [] if number in notes["unmarked"] else printed.get(str(number), [])  # a table of ticks has none
        places = places_of([(value["read"], value["engine"]) for value in values], numbers)
        wrong += disagreements(number, values)
        entry = {"size": pictures[number][0], "area": pictures[number][1], "summary": dashes(british(page["summary_en"]))}
        entry["printed"] = page["printed_page"] if page["printed_page"] != str(number) else ""
        entry["headings"] = [[british(heading["en"]), heading["es"]] for heading in page["headings"]]
        entry["values"] = []
        for value, found in zip(values, places):
            engine, ours = scope(value["engine"])
            note = note_on(number, value["name"]) if ours else None
            entry["values"].append(without_nothing({
                "name": value["name"], "printed": [phrase(*amount) for amount in value["amounts"]], "converted": conversion_of(value),
                "for": engine, "elsewhere": not ours, "doubt": value["doubt"], "also": also(number, value["name"]), "places": [box_of(place, number) for place in found],
            }) | ({"note": note} if note is not None else {}))
        entry["tasks"] = [without_nothing(task) for task in tasks[number]]
        entry["faults"] = [[*(dashes(british(fault[key])) for key in ("symptom_en", "cause_en", "remedy_en")), fault["symptom_es"]] for fault in page["faults"]]
        entry["pictures"] = [[notes["misnumbered figures"].get(f'{number}/{figure["number"]}', figure["number"]), dashes(british(figure["shows_en"])), box_of(figure["box"], number)] for figure in page["figures"]]
        entry["parts"] = [british(part) for part in page["parts"]]
        entry["notes"] = cars_notes(number)
        covered = any(doubt["page"] == number for doubt in notes["doubts"])
        entry["doubts"] = [] if covered else [capital(british(doubt)).rstrip(".") for doubt in page["unclear"]]
        entry["text"] = spanish_text(number)
        book[number] = without_nothing(entry)
        for name, things in (("values", values), ("procedures", tasks[number]), ("faults", page["faults"]), ("pictures", page["figures"])):
            counts[name] += len(things)
        counts["values marked on their page"] += sum(1 for found in places if found)

    often = []
    for number, beginning in notes["often"]:
        found = [index for index, value in enumerate(book[number]["values"]) if value["name"].startswith(beginning) and not value.get("elsewhere")]
        if not found:
            sys.exit(f"{BOOK}.json: no value on page {number} begins with {beginning!r}")
        often.append([number, found[0]])
    unused = [note for key in ("this car", "doubts", "also") for note in notes[key] if "values" in note and not is_used(note, pages)]
    listed.write_text(json.dumps({
        "book": notes["book"], "chapters": [[chapter["name"], chapter["page"], chapter["sections"]] for chapter in notes["chapters"]],
        "often": often, "notes": [[note["says"], note.get("book", "")] for note in notes["this car"]], "pages": book,
    }, ensure_ascii=False, separators=(",", ":")))

    print(f"{len(book)} pages with " + ", ".join(f"{count} {name}" for name, count in counts.items()))
    print(f"{listed.name} {listed.stat().st_size // 1024} KB, pages {sum(p.stat().st_size for p in scans_folder.iterdir()) // 2**20} MB")
    if wrong:
        print("The two units don't agree:", *wrong, sep="\n  ")
    if unused:
        print(f"Notes in {BOOK}.json that fit nothing:", *unused, sep="\n  ")


def is_used(note, pages):
    first, last = note.get("pages", [note.get("page")] * 2)
    names = [british(spec["what_en"]) for number in range(first, last + 1) if number in pages for spec in pages[number]["specs"]]
    return any(re.search(note["values"], text, re.I) for name in names for text in (name, without_remarks(name)))


if __name__ == "__main__":
    if sys.argv[1:] not in ([book] for book in BOOKS):
        sys.exit(__doc__)
    main()
