"""Make the website's parts book from the scanned parts catalogue.

Usage: python3 tools/book.py

Reads what has been extracted from the catalogue (docs/catalogue/data), its scans and the car (its car.json),
and writes for the website:

  books/parts.json   the groups, their parts, and for every part number whether it is for this car
  books/parts/       the scans without their black borders, sideways drawings turned upright. They are for every car

Pages that have not been extracted yet are left out of the groups, so run this again when there are more.
fits.py has the rules for what is for this car. book.json, next to this script, has what the catalogue does
not say by itself: the English names of the groups, the accents that its capitals lack, which drawings are
printed sideways, and where the print is wrong or faded.
"""
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from fits import DEPENDS, NO, YES, judge, read_years, years_in_words
from places import ABOUT, BOOKS, PRIVATE
from wording import british

root = Path(__file__).resolve().parent.parent
catalogue, scans_folder, listed = root / "docs/catalogue", BOOKS / "parts", PRIVATE / "books/parts.json"
notes = json.loads(Path(__file__).with_name("book.json").read_text())

QUALITY = 45  # of the WebP pages; fine print stays readable
FAINT = 2.2  # how much darker faint lines are made
MARGIN = 50  # around the outermost numbers of a drawing, in pixels
CELL, REACH = 12, 2  # lines no further apart than two cells of 12 pixels belong together
VERDICTS = [YES, DEPENDS, NO]  # book.json has their places in this list


# Reading the extracted pages


def read_pages():
    pages = [json.loads(path.read_text()) for path in sorted((catalogue / "data").glob("p*.json"))]
    for page in pages:
        page["group"] = tidy_code(page["group"])
        for row in page["rows"]:
            correct(page["page"], row)
            if row["model"] and not re.fullmatch(r"[1-4](?:-[1-4])*", row["model"]):  # some lists have the engine in this column
                for key in ("variant", "variant_en"):
                    row[key] = ", ".join(filter(None, (row[key], row["model"])))
                row["model"] = ""
    return {page["page"]: page for page in pages}


def correct(page, row):
    """Where the print is wrong or the scan too faded, another line of the catalogue can tell what is meant."""
    for correction in notes["corrections"]:
        if correction["page"] == page and (row["fig"] in correction.get("figures", []) or row["number"] in correction.get("numbers", [])):
            row.update({"as read": row["number"]} | correction.get("set", {}) | {"says": correction["says"]})
            return


def tidy_code(code):
    """"A6.20" and "A 6.20" are the same group."""
    return re.sub(r"^([A-Z]) ?(\d)", r"\1 \2", code.strip())


def numbers_of(label):
    """The callout numbers a figure label stands for: "(4b)" is 4b, "27/29" runs from 27 to 29, "4, 5, 6 y 7" are four."""
    numbers = []
    for part in re.split(r"[ ,()+]+|\by\b", label):
        span = re.fullmatch(r"(\d+)/(\d+)", part)
        numbers += map(str, range(int(span[1]), int(span[2]) + 1)) if span else [part] if part else []
    return numbers


def short(label, numbers):
    """"4, 5, 6 y 7" and "4/7" are 4-7."""
    run = len(numbers) > 1 and numbers == [str(int(numbers[0]) + step) for step in range(len(numbers))]
    return f"{numbers[0]}-{numbers[-1]}" if run else label


def pair(pages):
    """Groups the pages into sections: one or more drawings, followed by the lists that belong to them.

    A group can have two of these (5.30 has the carburettor and its choke), so a new section starts at a
    drawing that follows a list, and at a list that begins again at figure 1.
    """
    sections = []
    for number, page in pages.items():
        if page["kind"] not in ("drawing", "table"):
            continue
        section = sections[-1] if sections and sections[-1]["code"] == page["group"] else None
        if section and section["lists"]:
            last, first = figure_number(section["lists"][-1]["rows"][-1:]), figure_number(page["rows"][:1])
            if page["kind"] == "drawing" or first == 1 and last > 5:
                section = None
        if not section:
            section = {"code": page["group"], "title": page["title"], "drawings": [], "lists": []}
            sections.append(section)
        section["drawings" if page["callouts"] or page["kind"] == "drawing" else "lists"].append(page)
        if page["kind"] == "drawing" and page["rows"]:
            section["lists"].append(page)
    return sections


def figure_number(rows):
    found = re.search(r"\d+", rows[0]["fig"]) if rows else None
    return int(found[0]) if found else 0


def figures_of(section):
    """The lines of a section by figure, each with the page it is on."""
    figures = {}
    for page in section["lists"]:
        for index, row in enumerate(page["rows"]):
            label = re.sub(r"[()]|\+", "", row["fig"]).strip() or row["part"]
            figures.setdefault(label, []).append((page, index, row))
    return figures


# What fits, and what is uncertain


def judge_all(sections, car):
    """The verdict on every line, by page and place in the list."""
    known, verdicts = {}, {}
    for _ in range(2):  # the second round can look up the larger parts that a line is for
        for section in sections:
            for lines in figures_of(section).values():
                results = judge([row for _, _, row in lines], car, lines[0][0]["title"], known)
                for (page, index, row), result in zip(lines, results):
                    verdicts[page["page"], index] = result
        known = {}
        for section in sections:
            for page in section["lists"]:
                for index, row in enumerate(page["rows"]):
                    verdict = verdicts[page["page"], index][0]
                    if row["number"] and VERDICTS.index(verdict) < VERDICTS.index(known.get(row["number"], NO)) or row["number"] not in known:
                        known[row["number"]] = verdict
    for section in sections:
        replaced = notes["replaced"].get(section["code"])
        for page in section["lists"] if replaced else []:
            for index, row in enumerate(page["rows"]):
                if verdicts[page["page"], index][0] != NO and row["years"].startswith("74/") and figure_number([row]) >= replaced["from figure"]:
                    verdicts[page["page"], index] = NO, replaced["reason"]
    return verdicts


# Notes of the extraction that do not mean that something is uncertain
CERTAIN = re.compile(
    r"variant|normalized|no brackets|not numbered|not included|column header|hyphens? (?:before|in) .*missing|hyphens are"
    r"|(?:without a|instead of first) hyphen|stray|ignored|confirmed|footnote|still legible|description (?:is|middle)"
    r"|star\b|parentheses",
    re.I,
)


def doubts_of(page):
    """What is not certain, by place in the list.

    The notes are free text that begins with the figure: "Fig 5, third row (BA-376047-S8B): first digit of...".
    """
    rows, doubts = page["rows"], {}
    for note in page["unclear"]:
        found = re.search(r"\bfigs?\.? ((?:\(?\d+[a-z]?\)?(?:,? and |, | ?[-–] ?)?)+)", note, re.I)
        if not found or CERTAIN.search(note):
            continue
        figures = []
        for part in re.split(r",? and |, ", re.sub(r"[()]", "", found[1])):
            span = re.fullmatch(r"(\d+) ?[-–] ?(\d+)", part.strip())
            figures += map(str, range(int(span[1]), int(span[2]) + 1)) if span else [part.strip(" -–")]
        lines = [index for index, row in enumerate(rows) if set(numbers_of(row["fig"])) & set(figures)]
        for index in meant(note, lines, rows):
            doubts[index] = tidy_note(note)
    for index, row in enumerate(rows):
        if "?" in row["number"] + row["years"] + row["qty"]:
            doubts.setdefault(index, "Some characters could not be read")
        if "says" in row:
            doubts[index] = row["says"]
    return doubts


def meant(note, lines, rows):
    """Which lines of a figure a note is about: those whose number or years it quotes, or the "second row"."""
    numbers = {index: rows[index].get("as read", rows[index]["number"]) for index in lines}
    quoted = [index for index in lines if len(numbers[index]) > 4 and numbers[index].replace("-", "") in note.replace("-", "")]
    quoted = quoted or [index for index in lines if rows[index]["years"] and f"'{rows[index]['years']}'" in note]
    unread = [index for index in quoted or lines if "?" in numbers[index] + rows[index]["years"] + rows[index]["qty"]]
    row = re.search(r"\b(first|second|third) row", note)
    counted = lines[["first", "second", "third"].index(row[1]) :][:1] if row else []
    return unread or quoted or counted or lines


def tidy_note(note):
    """"Fig 9 first row CANT. ('1') is smudged." as it is said beside the line itself."""
    if "shift" in note:
        return "The rows of the print do not line up here"
    text = re.sub(r"^figs? [^:]*: ", "", note.strip(" ."), flags=re.I)
    text = re.sub(r"^figs? [\d, and]+(?:(?:first|second|third) row )?(?:\('[^']*'\) )?(?:is |ha(?:s|ve) (?:an? )?)?", "", text, flags=re.I)
    text = re.sub(r" \(recorded as '[^']*'\)|[,;] recorded as '[^']*'|; revision date.*", "", text)
    for printed, plain in notes["said plainly"].items():
        text = text.replace(printed, plain)
    return text[:1].upper() + text[1:]


# Wording


def tidy_detail(row):
    """The English description of a line, without what is shown in another place."""
    text = british(row["variant_en"])
    text = re.sub(r"\bGHIA\b", "Ghia", text)
    text = re.sub(r'\b(GT|2\.3|Ghia|L)( ?- ?)?"SP"', r"\1 SP", text.replace('GT - "SP"', "GT SP")).replace('"SP"', "SP")
    text = re.sub(r"[,;]? ?\(?\+?\)? ?firm order(?: only)?\b", "", text, flags=re.I).strip(" ,;")
    return text[:1].upper() + text[1:]


def tidy_quantity(quantity):
    words = {"s/n": "as needed", ")-(": "by the metre", "?": ""}
    text = words.get(quantity, quantity)
    for spanish, english in (("Litro", "litre"), ("Lata", "tin of"), ("Botella", "bottle of"), ("Tambor", "drum of"), ("Tubo", "tube of"), ("lts.", "l"), ("lt.", "l"), ("Kg.", "kg"), ("c.c.", "cc")):
        text = text.replace(spanish, english)
    return re.sub(r"(\d)-(\d)", r"\1–\2", text)


def newest_first(entry):
    """The order of a part's lines: what fits comes first, and of that what came last."""
    (_, _, row), (verdict, _) = entry
    try:
        start = read_years(row["years"])[-1][0]
    except ValueError:
        start = 0
    return VERDICTS.index(verdict), 0 if verdict == NO else -start


class Texts:
    """Texts that many lines share are written once in book.json, and the lines have their places."""

    def __init__(self):
        self.places = {"": 0}

    def place(self, text):
        return self.places.setdefault(text, len(self.places))


def sentence(title):
    """"TAPA DE CILINDROS, VALVULAS" as it is written in a sentence. Words with a digit are numbers and stay."""
    words = (re.sub(r"[^\W\d_]+", spelled, word) if not re.search(r"\d", word) else word for word in title.split())
    text = " ".join(words)
    return text[:1].upper() + text[1:]


def spelled(word):
    return notes["spanish"].get(word[0].lower(), word[0].lower())


# Pictures


def borders(grey):
    """The black bands that the scanner left at the edges: left, top, right, bottom."""

    def band(bright):
        inside = gap = 0
        for place, share in enumerate(bright[: len(bright) // 6]):
            if share < 0.5:
                inside, gap = place + 1, 0
            else:
                gap += 1
                if gap > (12 if inside else 25):
                    break
        return inside

    height, width = grey.shape
    rows = (grey[:, width // 10 : -width // 10] > 185).mean(1)
    top, bottom = band(rows), height - band(rows[::-1])
    columns = (grey[top:bottom] > 185).mean(0)
    return band(columns), top, width - band(columns[::-1]), bottom


def drawn_area(grey, spots):
    """The part of a page that its drawing fills: all lines that begin between its numbers, and the numbers."""
    height, width = grey.shape
    across, down = zip(*spots)
    left, right = max(min(across) * width - MARGIN, 0), min(max(across) * width + MARGIN, width)
    top, bottom = max(min(down) * height - MARGIN, 0), min(max(down) * height + MARGIN, height)
    rows, columns = height // CELL, width // CELL
    inked = (grey[: rows * CELL, : columns * CELL] < 140).reshape(rows, CELL, columns, CELL).sum((1, 3)) > 5
    inside = (slice(int(top) // CELL, int(bottom) // CELL + 1), slice(int(left) // CELL, int(right) // CELL + 1))
    reached, before = np.zeros_like(inked), -1
    reached[inside] = inked[inside]
    edge = np.ones_like(inked)  # the heading, and the holes and shadows at the edges, are not part of it
    edge[rows // 14 : -rows // 14, columns // 14 : -columns // 14] = False
    inked &= reached | ~edge
    while reached.sum() > before:  # follow the lines out of the box
        before = reached.sum()
        for axis in (0, 1):
            reached = np.any([shifted(reached, step, axis) for step in range(-REACH, REACH + 1)], 0)
        reached &= inked
    if before:
        drawn = np.argwhere(reached) * CELL
        (first_row, first_column), (last_row, last_column) = drawn.min(0), drawn.max(0) + CELL
        left, top, right, bottom = min(left, first_column), min(top, first_row), max(right, last_column), max(bottom, last_row)
    return [round(float(share), 3) for share in (left / width, top / height, right / width, bottom / height)]


def shifted(cells, step, axis):
    """Like np.roll, but nothing comes in again at the other side."""
    moved = np.roll(cells, step, axis)
    index = [slice(None), slice(None)]
    index[axis] = slice(0, step) if step >= 0 else slice(step, None)
    moved[tuple(index)] = False
    return moved


def picture(number, callouts):
    """Saves a page for the website. Returns its size, its callouts, and the area its drawing fills."""
    scan, target = catalogue / f"pages/p{number:03d}.jpg", scans_folder / f"{number}.webp"
    page = Image.open(scan).convert("L")
    left, top, right, bottom = borders(np.asarray(page))
    turned = number in notes["sideways"]
    spots = [((callout["x"] * page.width - left) / (right - left), (callout["y"] * page.height - top) / (bottom - top)) for callout in callouts]
    page = page.crop((left, top, right, bottom))
    if turned:
        page, spots = page.transpose(Image.ROTATE_270), [(1 - down, across) for across, down in spots]
    if not target.exists() or target.stat().st_mtime < max(scan.stat().st_mtime, Path(__file__).stat().st_mtime):
        page.point([round(255 * min(level / 248, 1) ** FAINT) for level in range(256)]).save(target, quality=QUALITY, method=6)
    return page.size, spots, drawn_area(np.asarray(page), spots) if len(spots) > 1 else None


# Putting it together


def main():
    car, pages = json.loads(ABOUT.read_text()), read_pages()
    sections = pair(pages)
    verdicts = judge_all(sections, car)
    for folder in (scans_folder, listed.parent):
        folder.mkdir(parents=True, exist_ok=True)
    scans = sorted(int(path.stem[1:]) for path in (catalogue / "pages").glob("p*.jpg"))
    with ThreadPoolExecutor(4) as pool:
        pictures = dict(zip(scans, pool.map(picture, scans, [pages[number]["callouts"] if number in pages else [] for number in scans])))

    starts, codes = {}, Counter()  # where the references on the drawings lead
    for section in sections:
        starts.setdefault(section["code"], (section["drawings"] + section["lists"])[0]["page"])
    texts, counts, loose, lost = Texts(), Counter(), [], []
    book = {
        "car": car, "chapters": notes["chapters"], "sections": [], "callouts": {},
        "sizes": {number: size for number, (size, _, _) in pictures.items()},
        "areas": {number: area for number, (_, _, area) in pictures.items() if area},
    }

    for number, page in pages.items():
        for callout, place in zip(page["callouts"], pictures[number][1]):
            label = tidy_code(callout["n"])
            spot = [label, *(round(share, 4) for share in place)]
            if "." in label:  # a reference to another group; the gearbox drawings use the codes of an older edition
                spot[0] = notes["old codes"].get(label, label) if number < 317 else label
                spot.append(starts.get(spot[0], 0))
            book["callouts"].setdefault(number, []).append(spot)

    for section in sections:
        code, both = section["code"], section["drawings"] + section["lists"]
        name = notes["sections"].get(code, both[0]["title_en"])
        if isinstance(name, list):  # for groups with more than one section
            name = name[min(codes[code], len(name) - 1)]
        codes[code] += 1
        doubts = {page["page"]: doubts_of(page) for page in section["lists"]}
        drawn = {callout["n"] for page in section["drawings"] for callout in page["callouts"] if "." not in callout["n"]}
        listed, parts = set(), []
        for label, lines in figures_of(section).items():
            numbers = numbers_of(label) if re.match(r"\d|\w$", label) else []
            listed |= set(numbers)
            figure = short(label, numbers) if numbers else ""
            if drawn and numbers and not set(numbers) & drawn and "(" not in lines[0][2]["fig"]:
                lost.append(f"{code} {label}")
            shared = []
            for spanish in dict.fromkeys(row["part"] for _, _, row in lines):
                own = [(line, verdicts[line[0]["page"], line[1]]) for line in lines if line[2]["part"] == spanish]
                part = {"figure": figure, "name": british(own[0][0][2]["part_en"]), "spanish": spanish, "lines": []}
                if numbers and numbers != [figure]:
                    part["numbers"] = numbers
                for (page, index, row), (verdict, reason) in sorted(own, key=newest_first):
                    counts[verdict] += 1
                    supply = "not supplied" if row["not_supplied"] else "firm order" if "(+)" in row["fig"] or "firme" in row["variant"].lower() else ""
                    line = [
                        row["number"], page["page"], VERDICTS.index(verdict), tidy_quantity(row["qty"]),
                        *map(texts.place, (years_in_words(row["years"]), tidy_detail(row), reason, supply, doubts[page["page"]].get(index, ""))),
                    ]
                    while line[-1] == 0:
                        line.pop()
                    part["lines"].append(line)
                shared.append(part)
            parts += sorted(shared, key=lambda part: part["lines"][0][2])  # two things with one number: the one that fits comes first
        loose += [f'page {page["page"]}: {number}' for page in section["drawings"] for number in sorted({c["n"] for c in page["callouts"]} & drawn - listed)]
        book["sections"].append({
            "code": code, "name": name, "spanish": sentence(re.sub(r" - \d\d/.*", "", section["title"])),
            "drawings": [page["page"] for page in section["drawings"]], "lists": [page["page"] for page in section["lists"]], "parts": parts,
        })
    book["sections"].append({"code": "", "name": notes["about"]["name"], "spanish": "", "drawings": [], "lists": notes["about"]["pages"], "parts": []})
    book["texts"] = list(texts.places)
    listed.write_text(json.dumps(book, ensure_ascii=False, separators=(",", ":")))

    total = sum(counts.values())
    shares = ", ".join(f"{verdict} {counts[verdict]} ({100 * counts[verdict] / total:.0f}%)" for verdict in VERDICTS)
    missing = [number for number in scans if number not in pages]
    print(f"{len(sections)} sections with {total} lines. For this car: {shares}")
    print(f"{listed.name} {listed.stat().st_size // 1024} KB, pages {sum(p.stat().st_size for p in scans_folder.iterdir()) // 2**20} MB")
    if missing:
        print(f"{len(missing)} pages are not extracted yet: {', '.join(map(str, missing))}")
    print(f"{len(loose)} numbers on drawings that no list explains: {'; '.join(loose)}")
    print(f"{len(lost)} figures that are not on their drawing, although the list does not say so: {', '.join(lost)}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    main()
