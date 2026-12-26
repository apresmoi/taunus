"""Decide whether a line of the parts catalogue is for one particular car, described in docs/car.json.

The catalogue explains its codes on pages 3, 4, 15 and 16. The model column says 2 for the four-door
saloon and 4 for the coupé, and nothing for both. The years "81/3-83" run from 1981 to March 1983.
In the descriptions C/M is a manual gearbox, C/A an automatic one, D/P power steering, A/A air
conditioning, and "SP" the sporty GT or its engine.

The lines of one figure explain each other, so judge() looks at all of them together:
  - A part listed "83/" took over in the middle of 1983 if the one before it is listed "82/3-83".
  - A line that names what this car has (the SP, five speeds, power steering...) takes the place of the
    general lines beside it: those are for the other cars.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from itertools import product

YES, DEPENDS, NO = "yes", "depends", "no"
FIRST_YEAR, LAST_YEAR = 74, 84  # what the catalogue covers
FOREVER = 100 * 12
MONTHS = "January February March April May June July August September October November December".split()

COLOURS = {
    "amarillo": "yellow", "azul": "blue", "beige": "beige", "blanco": "white", "borgona": "burgundy", "chinchilla": "chinchilla",
    "gris": "grey", "habano": "havana", "naranja": "orange", "negro": "black", "nogal": "walnut", "nutria": "otter brown",
    "rojo": "red", "silver": "silver", "tabaco": "tobacco", "tostado": "tan", "verde": "green", "vicuna": "vicuña",
}
PAINTS = {"blanco tunez": "Tunis white", "azul espacial": "space blue", "rojo morisco": "Moorish red", "gris albatros": "albatross grey"}
GLASS = {"claro": "clear", "tonalizado": "tinted"}
RADIOS = {"am": "AM", "am/fm": "AM/FM"}
MAKES = r"\b(ate|bendix|cibie|fitam|philco|sicom)\b"
PLACES = {  # words that say where on the car a part goes, by the spelling they are compared in
    "der": "right", "izq": "left", "sup": "upper", "superior": "upper", "inf": "lower", "inferior": "lower", "ext": "outer",
    "exterior": "outer", "int": "inner", "interior": "inner", "del": "front", "delantera": "front", "delantero": "front",
    "tras": "rear", "trasera": "rear", "trasero": "rear", "primario": "first", "secundario": "second",
    "conductor": "driver", "acompanante": "passenger",
}
JOINING = {"", "a", "con", "e", "en", "o", "para", "sin", "solo", "uso", "uso con", "uso sin", "y"}
REMARK = re.compile(  # what does not limit the cars a line is for
    r"pedido en firme|ver |inclu|suministrad|solicitar|al solicitar|para (?:unidades|reempl|anos)|complementa|se uso|cortar|"
    r"componente|piezas|pintada|tapizado de cuero|vinilo"
)
SIZE = re.compile(r"std\b|estandar|espesor|est\. |no\. |d\.e\.|d\.i\.|long|largo|m\d|\d*[.,]?\d+(?: ?x| ?mm|$| ?-)")
NUMBER = r"[0-9A-Z]+(?:-[0-9A-Z]+)+(?:/\w+(?:-[A-Z]+)?)?"
MARKED = {  # lines for one type of a larger part, by the mark on it: "para caja 81BR-3N503-A"
    "steering gear": r"(?i:\bpara cajas?(?: identificadas?)?) ",
    "alternator": r"(?i:\bpara alternador(?:es)? identificados?(?: como)?) ",
    "starter motor": r"(?i:\bmotor de arranque.*identificado) ",
    "brake caliper": r"(?i:\busar con calibre) ",
    "fuel pump": r"(?i:\bbomba \w+ \(?identificada con) ",
    "compressor": r"(?i:\buso con compresor identificado) ",
}


# Years


def month_number(text, month_if_missing):
    """"83" or "3-83" as a month counted from January 1900."""
    found = re.fullmatch(r"(?:(\d\d?)-)?(\d\d)", text)
    if not found or not FIRST_YEAR <= int(found[2]) <= LAST_YEAR:
        raise ValueError(f"not a year: {text!r}")
    month = int(found[1] or month_if_missing)
    if not 1 <= month <= 12:
        raise ValueError(f"not a month: {text!r}")
    return int(found[2]) * 12 + month - 1


def read_years(text):
    """The periods in a year column, as pairs of months counted from January 1900, both included.

    "74/80" ends in December 1980, "82/" does not end and "81" is that year only. Either year can have a
    month before it: "79/3-83", "11-74/76". Raises ValueError for what makes no sense.
    """
    periods = []
    for part in re.split(r"\s*[,;]\s*", text.strip()):
        part = re.sub(r"^(\d\d)-(\d\d?-\d\d)$", r"\1/\2", part)  # misprints in the catalogue: 81-9-81
        part = re.sub(r"^(.+/.+)/$", r"\1", part)  # and 74/10-75/
        first, slash, last = part.partition("/")
        if not slash:
            last = first
        start = month_number(first, 1)
        end = month_number(last, 12) if last else FOREVER
        if start > end:
            raise ValueError(f"ends before it starts: {part!r}")
        periods.append((start, end))
    return periods


def readings(years):
    """All that a year column with unreadable digits can mean: "75/8-7?" is one of 75/8-75 to 75/8-79."""
    for digits in product("0123456789", repeat=years.count("?")):
        reading = years
        for digit in digits:
            reading = reading.replace("?", digit, 1)
        try:
            yield read_years(reading)
        except ValueError:
            pass


def months_built(car):
    """The months in which the car can have been built."""
    return [car["year"] % 100 * 12 + month - 1 for month in ([car["month"]] if car["month"] else range(1, 13))]


def months_covered(years, car):
    """Those of the car's months that a year column covers. None if the print does not tell."""
    answers = {
        frozenset(month for month in months_built(car) if any(start <= month <= end for start, end in periods))
        for periods in readings(years)
    }
    return set(answers.pop()) if len(answers) == 1 else None


def in_words(month, short=False):
    name = MONTHS[month % 12]
    return f"{name[:3] if short else name} {1900 + month // 12}"


def years_in_words(years):
    """"81/3-83" becomes "1981 – Mar 1983". What cannot be read stays as it is printed."""
    try:
        periods = read_years(years)
    except ValueError:
        return years
    texts = []
    for start, end in periods:
        first = str(1900 + start // 12) if start % 12 == 0 else in_words(start, short=True)
        last = str(1900 + end // 12) if end % 12 == 11 else in_words(end, short=True)
        if end == FOREVER:
            texts.append(f"{first} on")
        elif start // 12 < end // 12:
            texts.append(f"{first} – {last}")
        elif end - start == 11:
            texts.append(last)
        else:
            texts.append(f"{MONTHS[start % 12][:3]} – {in_words(end, short=True)}" if start < end else in_words(end, short=True))
    return ", ".join(texts)


def out_of_time(periods):
    """Why the car is not of that time."""
    start, end = periods[-1]
    if end == FOREVER:
        return f"From {1900 + start // 12 if start % 12 == 0 else in_words(start)}"
    if end - start == 11 and start % 12 == 0:
        return f"Only in {1900 + end // 12}"
    return f"Until {1900 + end // 12 if end % 12 == 11 else in_words(end)}"


# What the descriptions say


def plain(text):
    """Without accents and with one kind of quotation mark, for comparing."""
    text = re.sub("[“”«»]|''", '"', text)
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


class Conditions:
    """The versions of the car that a text names, and the other details in it."""

    def __init__(self, text):
        self.text = plain(text)
        self.marks, self.marked = [], ""  # what stands on the larger part that the line is for, and which part that is
        for kind, beginning in MARKED.items():
            found = re.search(beginning + "([^;]*)", self.text)
            if found:
                self.marks, self.marked = re.findall(rf"{NUMBER}|\b[A-Z]+\d+\b", found[1]), kind
                self.text = self.text[: found.start()] + self.text[found.end() :]
        self.engines = self.any_of({
            "2.3 SP": r'\b2[.,]3 *"?SP\b"?|\b[Mm]otor *"?SP\b"?',
            "2.3": r"(?<![\w.,])(?<!x )2[.,]3(?!\w| ?mm)",
            "2.0": r"(?<![\w.,])(?<!x )2[.,]0(?!\w| ?mm)",
        })
        self.trims = self.any_of({
            "Ghia SP": r'\bGHIA *"SP"',
            "Ghia S": r'\bGHIA *"S"|\bEmblema "S"',
            "GT SP": r'(?:\bGT[ -]*)?"?\bSP5?\b"?',
            "plain GT": r"\bGT *\(std\)",
            "GXL": r"\bGXL\b",
            "Ghia": r"\bGHIA\b",
            "GT": r"\bGT\b",
            # The L is the one with 45/40 W bulbs; the others have halogen headlamps (page 202).
            "L": r'(?<![\w"/.])(?<!\d-)L(?![\w"/.])|\bEmblema "L"|\b[Ll]ampara 4[05]/4[05] W',
        })
        self.gearboxes = self.any_of({"manual": r"\bC/M\b|(?i:\bcaja manual\b)", "automatic": r"\bC/A\b|(?i:\bcaja automatica\b)"})
        self.gears = {int(found[0]) for found in self.take(r"\b[45] *(?i:veloc\.|velocidades\b|vel\.)")}
        self.power_steering = self.with_or_without("D/P")
        self.air_conditioning = self.with_or_without("A/A")
        self.vinyl_roof = self.with_or_without("techo vinilico")
        self.console = self.with_or_without("consola")
        self.rear_doors = bool(self.take(r"(?i:\bpuertas tras(?:eras\b|\.))"))
        self.places, self.sizes, self.details = set(), set(), set()
        for detail in re.split(r"[,;](?!\d)| -|- |[()]", self.text):
            self.sort(re.sub(r"\s+", " ", detail).strip(' -.,;:/+"').lower())

    def take(self, pattern):
        """Finds a pattern and removes it, so that nothing is read twice."""
        found = [match[0] for match in re.finditer(pattern, self.text)]
        self.text = re.sub(pattern, " ", self.text)
        return found

    def any_of(self, patterns):
        return {name for name, pattern in patterns.items() if self.take(pattern)}

    def with_or_without(self, thing):
        """{True} for "con A/A", {False} for "sin A/A", both for "con y sin A/A"."""
        both = self.take(rf"(?i:\bcon y sin {thing}\b)")
        without = self.take(rf"(?i:\b(?:sin|ni) {thing}\b)")
        having = self.take(rf"(?i:(?:\bcon )?\b{thing}\b)")
        return {True for _ in both + having} | {False for _ in both + without}

    def sort(self, detail):
        words = [word for word in re.split(r"[ .]+", detail) if word not in ("", "e", "y")]
        if words and all(word in PLACES for word in words):
            self.places |= {PLACES[word] for word in words}
        elif SIZE.match(detail):
            self.sizes.add(detail)
        elif detail not in JOINING and not REMARK.match(detail):
            self.details.add(re.sub(r"^(?:uso con|uso|para|con|en) ", "", detail))

    @property
    def colour(self):
        words = [re.sub("^c/", "", detail).split(" ")[0] for detail in sorted(self.details)]
        return next((word for word in words if word in COLOURS), "")


# Judging


@dataclass
class Line:
    """A line of the catalogue on its way to a verdict."""

    row: dict
    months: set  # those of the car's months for which it is listed
    periods: list  # when it is listed; empty if the years cannot be read
    says: Conditions
    of_part: Conditions
    marks: list = field(default_factory=list)
    marked: str = ""
    against: str = ""  # why it is not for this car
    unsure: list = field(default_factory=list)  # why it may not be

    @property
    def alive(self):
        return not self.against

    def names(self):
        """What this car has and the line asks for."""
        told = (self.says, self.of_part)
        named = {"model"} if len(self.row["model"]) == 1 else set()
        if any("GT SP" in c.trims or "2.3 SP" in c.engines for c in told):
            named.add("SP")
        else:
            named |= {"GT" for c in told if "GT" in c.trims} | {"2.3" for c in told if c.engines == {"2.3"}}
        named |= {"manual" for c in told if c.gearboxes == {"manual"} or c.gears}
        named |= {"gears" for c in told if c.gears}
        named |= {"steering" for c in told if c.power_steering == {True}}
        named |= {"air" for c in told if c.air_conditioning == {True}}
        return named

    def beside(self, lines):
        """The other lines for the same place on the car."""
        return [other for other in lines if other is not self and other.alive and other.says.places == self.says.places]


OWNERS = {  # what a line can name, most telling first
    "gears": "The five-speed gearbox", "SP": "The GT SP", "steering": "Power steering", "air": "Air conditioning",
    "manual": "The manual gearbox", "2.3": "The 2.3 engine", "GT": "The GT",
}


def judge(rows, car, title="", known=None):
    """A verdict and a short reason for each of the lines of one figure.

    `title` is the heading of their list, which can limit them too ("caja automatica", "74/80"). `known` holds
    the verdicts on part numbers from an earlier round, for lines that are for one type of a larger part.
    """
    known = known or {}
    heading, span = Conditions(re.sub(r"\d\d/.*", "", title)), re.search(r"\d\d/[\d-]*", title)
    lines = [on_its_own(row, car, heading, known) for row in rows]
    if span and months_covered(span[0], car) == set():  # "PISO 74/80": the lines say "74/", but another page goes on from there
        time = out_of_time(read_years(span[0]))
        for line in lines:
            line.against = line.against or f"This page is for cars {time[0].lower()}{time[1:]}"
    for line in lines:
        check_colour(line, lines, car)
    for line in lines:
        take_over(line, lines)
    for line in lines:
        make_way(line, lines)
    for line in lines:
        if line.alive:
            compare(line, lines, known)
    return [conclude(line, car) for line in lines]


def on_its_own(row, car, heading, known):
    """A line as far as it can be judged without the others."""
    years = row["years"]
    produced = re.search(r"producidos entre el \d+-(\d+-\d\d) y el \d+-(\d+-\d\d)", row["variant"])
    if produced and not years:
        years = f"{produced[1]}/{produced[2]}"
    months = months_covered(years, car)
    periods = [] if months is None else list(readings(years))[-1]
    line = Line(row, set(months_built(car)) if months is None else months, periods, Conditions(row["variant"]), Conditions(row["part"]))
    if row["model"] and str(car["model"]) not in row["model"]:
        line.against = "For the four-door saloon" if car["model"] == 4 else "For the coupé"
    elif not line.months:
        line.against = out_of_time(periods)
    elif row["variant"] == "EXTERIOR" and row["number"] and COLOURS.get(line.of_part.colour) != car["colour"]:  # the list of paints
        line.against = f"Another colour; this car is {car['colour']}"
    else:
        line.against = misfit(heading, car) or misfit(line.of_part, car) or misfit(line.says, car)
    if not periods:
        line.unsure.append("The years cannot be read" if years else "No years are printed")

    marked = line.says if line.says.marks else heading
    line.marks, line.marked = [mark for mark in marked.marks if may_have(mark, car, known) is not False], marked.marked
    if marked.marks and not line.marks and line.alive:
        if marked.marked == "steering gear" and car["power_steering"]:
            line.against = "For the manual steering gear"
        else:
            line.against = f"For the {marked.marked} marked {listed(marked.marks)}, not on this car"
    return line


def misfit(conditions, car):
    """Why a description is not about this car, or an empty text."""
    sporty = car["trim"] == "GT SP"  # which has its own version of the engine
    if conditions.rear_doors and car["model"] == 4:
        return "For the four-door saloon"
    if conditions.engines and not conditions.engines & ({car["engine"], f'{car["engine"]} SP'} if sporty else {car["engine"]}):
        return f"For the {listed(sorted(conditions.engines))} engine"
    if conditions.gearboxes and car["gearbox"] not in conditions.gearboxes:
        return f"For the {listed(conditions.gearboxes)} gearbox"
    if conditions.gears and car["gears"] not in conditions.gears:
        return f"For the {'four' if 4 in conditions.gears else 'five'}-speed gearbox"
    if conditions.trims and not conditions.trims & ({"GT SP", "GT"} if sporty else {car["trim"]}):
        order = ["L", "GXL", "Ghia", "Ghia S", "Ghia SP", "GT", "plain GT", "GT SP"]
        return f"For the {listed(sorted(conditions.trims, key=order.index))}"
    for asked, thing in (
        (conditions.power_steering, "power_steering"), (conditions.air_conditioning, "air_conditioning"),
        (conditions.vinyl_roof, "vinyl_roof"), (conditions.console, "console"),
    ):
        if asked and car[thing] not in asked:
            return f"For cars {'with' if True in asked else 'without'} {'a ' if thing in ('vinyl_roof', 'console') else ''}{thing.replace('_', ' ')}"
    return ""


def listed(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def both_numbers(mark):
    """"77BR-2010/11-A" stands for 77BR-2010-A and 77BR-2011-A, "80BR-10300-A/B" for 80BR-10300-A and -B."""
    found = re.fullmatch(r"(.+-)(\w+)/(\w+?)(-[A-Z]+)?", mark)
    if not found:
        return [mark]
    start, first, second, end = found[1], found[2], found[3], found[4] or ""
    return [start + first + end, start + first[: -len(second)] + second + end]


def may_have(mark, car, known):
    """Whether the car can have the larger part with this mark. None if the catalogue does not tell."""
    verdicts = [known[number] for number in both_numbers(mark) if number in known]
    if verdicts:
        return any(verdict != NO for verdict in verdicts)
    if re.search(r"-3N?50[37]-", mark):  # steering gears: 3N503 is the one with power steering
        return ("3N503" in mark) == car["power_steering"]
    return None


def is_stripe(line):
    return line.row["part"].startswith("Banda dec")


def check_colour(line, lines, car):
    """Trim in another colour is out if the same is listed in the car's own colour."""
    colour = line.says.colour
    if not line.alive or not colour or line.says.sizes or is_stripe(line) or COLOURS[colour] == car["interior"]:
        return
    if f"c/{colour}" in line.says.details:
        line.against = f"To go with {COLOURS[colour]} trim"
        return
    paint = next((PAINTS[detail] for detail in line.says.details if detail in PAINTS), None)
    if paint:
        line.unsure.append(f"Painted {paint}; not listed in {car['colour']}")
    elif any(not other.says.colour or COLOURS[other.says.colour] == car["interior"] for other in line.beside(lines)):
        line.against = f"In {COLOURS[colour]}; this car is {car['interior']} inside"
    else:
        line.unsure.append(f"Listed in {COLOURS[colour]} only")


def same_place(one, other):
    return one.says.places <= other.says.places or other.says.places <= one.says.places


def take_over(line, lines):
    """A part listed "83/" begins when the one before it ends, if that is later in 1983."""
    if not (line.alive and line.periods and line.periods[0][0] % 12 == 0):
        return
    begins = line.periods[0][0]
    for other in lines:
        details, before = line.says.details, other.says.details
        if other is line or not (other.alive and other.periods and same_place(line, other)) or not (details <= before or before <= details):
            continue
        ends = other.periods[-1][1]
        if begins <= ends < begins + 11:
            line.months -= set(range(begins, ends + 1))
            if not line.months:
                line.against = f"From {in_words(ends + 1)}"


def make_way(line, lines):
    """A line that names more of what this car has replaces the ones that name less, for as long as it applies."""
    mine = line.names()
    for other in lines:
        theirs = other.names()
        more = theirs - mine - {"model"}
        if not (line.alive and other.alive and other.periods and more and ("SP" in more or theirs > mine)):
            continue
        if not same_place(line, other) or not other.says.details <= line.says.details or line.marks and not other.marks:
            continue
        if "SP" not in more and other.says.sizes != line.says.sizes:  # the sizes of a set of shims or weights
            continue
        line.months -= other.months
        if not line.months:
            owner = next(owner for name, owner in OWNERS.items() if name in more)
            same = other.row["number"] == line.row["number"]
            line.against = f"{owner} has its own line" if same else f"{owner} has its own: {other.row['number']}"


def compare(line, lines, known):
    """What has to be looked up on the car, because the lines beside this one differ in it: a mark, a size, the glass..."""
    beside = [other for other in line.beside(lines) if other.months & line.months]

    if line.marks:
        numbers = [number for mark in line.marks for number in both_numbers(mark)]
        bases = {number.split("-")[1] for number in numbers if "-" in number}
        rivals = [number for number, verdict in known.items() if verdict != NO and number not in numbers and bases & set(number.split("-")[1:2])]
        if rivals or any(other.marks != line.marks for other in beside) or not any(number in known for number in numbers):
            line.unsure.append(f"Only if the {line.marked} is marked {' or '.join(line.marks)}")
    elif any(other.marks for other in beside):
        other = next(other for other in beside if other.marks)
        line.unsure.append(f"Unless the {other.marked} is marked {' or '.join(other.marks)}")

    sizes, others = line.says.sizes, {size for other in beside for size in other.says.sizes} - line.says.sizes
    if sizes:
        standard = any(size.startswith("std") for size in sizes)
        if standard and line.says.colour:
            line.unsure.append(f"Grade {COLOURS[line.says.colour]}: match the colour mark on the block")
        elif not standard and any(size.startswith("std") for size in others):
            line.unsure.append("Only if the engine was machined to this size")
        elif not standard and others:
            line.unsure.append("Comes in several sizes: measure first")
        return

    if is_stripe(line) and any(other.says.colour != line.says.colour for other in beside):
        line.unsure.append(f"Stripes in {COLOURS[line.says.colour]}")
    for choices, text in ((GLASS, "With {} glass"), (RADIOS, "For the {} radio")):
        for detail in line.says.details & choices.keys():
            if any(other.says.details & (choices.keys() - {detail}) for other in beside):
                line.unsure.append(text.format(choices[detail]))
    make, *others = [re.search(MAKES, " ".join(each.says.details)) for each in [line, *beside]]
    if make and any(other and other[1] != make[1] for other in others):
        line.unsure.append(f"Only for the make {make[1].title()}")


def conclude(line, car):
    if line.against:
        return NO, line.against
    built = months_built(car)
    if line.months != set(built):
        first, last = min(line.months), max(line.months)
        period = f"Until {in_words(last)}" if first == built[0] else f"From {in_words(first)}" + ("" if last == built[-1] else f" to {in_words(last)}")
        return DEPENDS, "; ".join([period, *line.unsure])
    if line.unsure:
        return DEPENDS, "; ".join(line.unsure)
    trims = line.says.trims | line.of_part.trims
    if car["trim"] == "GT SP" and "GT" in trims and "GT SP" not in trims:
        return YES, "Listed for the GT; the SP is not named"
    return YES, ""
