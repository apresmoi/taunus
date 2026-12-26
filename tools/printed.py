"""Find where on a page of the workshop manual a value is printed.

tools/numbers.swift has read the numbers on the scans, with their places. A value such as "11.5-12.43"
is looked for as 11,5 and 12,43 close together. The tables have a column for the 2.0 and one for the 2.3,
and the same number can stand in several rows, so the order of the values on the page decides then. If
that does not settle it, all the places are returned: one of them is right.
"""
import re

SAME_LINE = 0.012  # of the page's height
NEXT_LINE = 0.034
MOST = 4  # places of one value; a number that is everywhere tells nothing
UNITS = {  # what stands after a number, for those that are too common without it
    "mm": r"mm|mil[ií]", "kgm": r"kgm|mkg|kgr?m", "°": r"°|º|grad", "rpm": r"rpm|.pm|rev|vuel", "litres": r"l(?:i?ts?|itr)", "V": r"v", "W": r"w|vat", "s": r"seg",
    "teeth": r"dient", "kg": r"kg", "A": r"amp", "cm³": r"c", "°C": r"°|º|grad", "g": r"gra?m?", "turns": r"vuelt", "psi": r"l", "lb-ft": r"l", "lb-in": r"l", "in": r"pul|\"|”",
}


def places_of(values, words):
    """For every value, given as (amounts, engine), its places on the page as [left, top, right, bottom].

    `words` are the page's words with a digit: [word, the word after it, left, top, right, bottom].
    """
    found = [column(candidates(amounts, words), engine) for amounts, engine in values]
    settled = [places if len(places) == 1 else None for places in found]
    for index, places in enumerate(found):  # two values with the same number in two rows: first come, first served
        same = [other for other, others in enumerate(found) if others == places]
        if len(same) == len(places) > 1:
            settled[index] = [places[same.index(index)]]
    for index, places in enumerate(found):  # a place between those of the values before and after it
        if settled[index] is None and places:
            above = max((settled[other][0][1] for other in range(index) if settled[other]), default=0)
            below = min((settled[other][0][1] for other in range(index + 1, len(found)) if settled[other]), default=1)
            between = [place for place in places if above - SAME_LINE <= place[1] <= below + SAME_LINE]
            settled[index] = between if between and len(between) < len(places) else places
    return [places if places and len(places) <= MOST else [] for places in settled]


def candidates(amounts, words):
    """Every place where the first of the amounts is printed that is there at all."""
    for value, unit in amounts:
        code = re.sub(r"[^A-Z0-9]", "", value.upper())
        if re.search(r"[A-Z]{2}.*\d|^\d(?:-\d){3}$", value):  # a part number, or the firing order
            places = [list(box) for word, _, *box in words if code in re.sub(r"[^A-Z0-9]", "", word.upper())]
        else:
            places = sequences([float(number) for number in re.findall(r"\d+(?:\.\d+)?", re.split(r" at | per | \(", value)[0])], unit, words)
        if places:
            return places
    return []


def sequences(wanted, unit, words):
    """The places where these numbers follow each other."""
    if not wanted:
        return []
    numbers = [(readings(text), word, after, box) for word, after, *box in words for text in re.findall(r"\d+(?:[.,]\d+)?", word)]
    common = len(wanted) == 1 and wanted[0] == int(wanted[0]) and wanted[0] < 100
    unit = "°" if unit.startswith("° ") else unit
    places = []
    for start, (reading, word, after, first) in enumerate(numbers):
        if wanted[0] not in reading:
            continue
        if common and not (unit in UNITS and re.search(rf"(?<!\w)(?:{UNITS[unit]})|\d(?:{UNITS[unit]})", f"{word} {after}", re.I)):
            continue
        boxes, at = [first], start
        for number in wanted[1:]:
            at = next((next_ for next_ in range(at + 1, min(at + 4, len(numbers))) if number in numbers[next_][0] and near(boxes[-1], numbers[next_][3])), None)
            if at is None:
                break
            boxes.append(numbers[at][3])
        if len(boxes) == len(wanted):
            place = [min(box[0] for box in boxes), min(box[1] for box in boxes), max(box[2] for box in boxes), max(box[3] for box in boxes)]
            if place not in places:
                places.append(place)
    return places


def readings(text):
    """"12,43" is 12.43, and "2.000" can be two thousand."""
    values = {float(text.replace(",", "."))}
    if re.fullmatch(r"\d{1,3}\.\d{3}", text):
        values.add(float(text.replace(".", "")))
    return values


def near(one, other):
    """To the right in the same line, or in the next one."""
    down = other[1] - one[1]
    return abs(down) < SAME_LINE and -0.005 < other[0] - one[0] < 0.3 or SAME_LINE <= down < NEXT_LINE and other[0] < one[0]


def column(places, engine):
    """Of places side by side, the one in the column of that engine: the 2.3 is on the right."""
    kept = []
    for place in sorted(places, key=lambda place: (place[1], place[0])):
        beside = next((other for other in kept if abs(other[1] - place[1]) < SAME_LINE), None)
        if beside is None:
            kept.append(place)
        elif (place[0] > beside[0]) == (engine != "2.0"):
            kept[kept.index(beside)] = place
    return kept
