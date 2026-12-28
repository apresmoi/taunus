"""Put the texts of the website's data into Argentine Spanish.

Usage: python tools/lang.py                 writes the files, and counts what still has no Spanish
       python tools/lang.py --ask FOLDER    writes down what has none, for translators, in files of about 2,500 words
       python tools/lang.py --names FOLDER  the same for the Spanish names that everything has, to be looked over
       python tools/lang.py --check FILE... looks at what came back, such as guide-01.es.txt, beside what was asked
       python tools/lang.py --take FILE...  and takes it in, except for lines that fail a check

The data is written in English. lang/es/ has the Spanish of each text as {English: Spanish}, one file for each set of data,
app.json for the texts of the website itself, and names.json where a Spanish name in the data is to be a better one. What is about the owner's own car is in
cars/<id>/mine/lang/es/. lang/glossary.md says how to write.

Run this last, after whatever has changed the data. It writes the website's Spanish files, such as guide.es.json beside
guide.json, and puts the better names into both.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from places import MINE, PRIVATE, PUBLISHED, ROOT

SITE = ROOT / "web/public"
WORDS = 2500  # in one file for a translator

# For each set of data: its file, what to write above the texts of a thing, and where its texts are. "[]" is each entry of
# a list, "[0]" the first one, and "*" each entry of a table.
BOOK = """book.title book.subtitle book.about book.search book.missing.[].[0] chapters.[].[0] chapters.[].[2].[].[1] notes.[].[0] pages.*.summary
    pages.*.values.[].name pages.*.values.[].printed.[] pages.*.values.[].converted pages.*.values.[].for pages.*.values.[].doubt pages.*.values.[].also
    pages.*.tasks.[].name pages.*.tasks.[].steps.[] pages.*.faults.[].[0] pages.*.faults.[].[1] pages.*.faults.[].[2] pages.*.pictures.[].[1]
    pages.*.parts.[] pages.*.doubts.[]"""
SETS = {
    "guide": (PUBLISHED / "guide/guide.json", {
        "parts.[]": "Part of the car: {name} = {es}", "problems.[]": "Problem: {name} = {es}", "problems.[].checks.[]": "Check of the part “{part}”: {name}",
    }, """note parts.[].does parts.[].where parts.[].removal.before.[] parts.[].removal.then parts.[].values.[].what parts.[].values.[].value problems.[].stop problems.[].first
        problems.[].checks.[].name problems.[].checks.[].do.[] problems.[].checks.[].good problems.[].checks.[].bad problems.[].checks.[].fix
        problems.[].checks.[].care"""),
    "circuits": (PUBLISHED / "circuits/circuits.json", {
        "circuits.[]": "Circuit: {name} = {es}", "circuits.[].ways.[]": "One way of the current: {name}",
    }, """circuits.[].live circuits.[].ways.[].name circuits.[].ways.[].steps.[].name circuits.[].ways.[].steps.[].at circuits.[].ways.[].steps.[].note
        circuits.[].ways.[].steps.[].earth circuits.[].measure circuits.[].notes"""),
    "search": (PUBLISHED / "search/search.json", {"entries.[]": "What to compare before buying: {key}"},
        "entries.[].compare entries.[].size.what entries.[].size.carries entries.[].size.*.how entries.[].size.ends entries.[].size.compare"),
    "shop": (PUBLISHED / "shop/shop.json", {"[]": "Sold in shops: {maker} {code}"}, "[].name [].why [].shop [].sizes.[].what [].sizes.[].size"),
    "tuning": (PUBLISHED / "tuning/program.json", {
        "stages.[]": "Stage of the tune-up: {title}", "stages.[].steps.[]": "Step: {title}", "stages.[].steps.[].readings.[]": "What to read: {name}",
        "stages.[].steps.[].outcomes.[]": "What it can turn out to be",
    }, """title intro.[] stages.[].title stages.[].steps.[].title stages.[].steps.[].why stages.[].steps.[].instructions.[] stages.[].steps.[].care
        stages.[].steps.[].readings.[].name stages.[].steps.[].readings.[].unit stages.[].steps.[].readings.[].limits.[].label
        stages.[].steps.[].readings.[].options.[].label stages.[].steps.[].outcomes.[].when stages.[].steps.[].outcomes.[].means
        stages.[].steps.[].outcomes.[].next mixture.title mixture.notes.[].text mixture.table.[].speed mixture.table.[].load mixture.table.[].circuit
        mixture.table.[].limits.[].label mixture.table.[].check mixture.jetSizing.title mixture.jetSizing.instructions.[]"""),
    "tools": (PUBLISHED / "tuning/tools.json", {"tools.[]": "Tool to buy or borrow: {name} = {es}"},
        "notes.[] tools.[].spec tools.[].avoid tools.[].value tools.[].offers.[].name tools.[].offers.[].note"),
    "specs": (SITE / "specs.json", {"specs.[]": "Figures to look up: {name} = {es}"}, """about specs.[].lines.[].what specs.[].lines.[].value
        specs.[].lines.[].for specs.[].lines.[].detail specs.[].doubt specs.[].say specs.[].order.caption"""),
    "family": (SITE / "family.json", {"groups.[]": "A shape of the body", "versions.[]": "Version sold {years}: {name}", "colours.*": "Paint: {name}"},
        "groups.[].title groups.[].text versions.[].name versions.[].years versions.[].engine versions.[].signs versions.[].market colours.*.en"),
    # The owner's own car
    "mine": (PRIVATE / "guide/mine.json", {"findings.[]": "Seen or heard on the owner's car: {title}"}, """findings.[].title findings.[].seen
        findings.[].matters findings.[].check notes.parts.*.[] notes.problems.*.first.[] notes.problems.*.checks.*.[] notes.circuits.*.notes.[]
        notes.circuits.*.steps.*.[] notes.search.*.[] notes.shop.*.[] notes.tuning.intro.[] notes.tuning.steps.*.[] notes.tuning.tools.*.[]"""),
    "alignment": (PRIVATE / "alignment/alignment.json", {
        "lines.[]": "Out of line: {title}", "changes.[]": "Not as Ford made it: {name}", "straight.[]": "In line: {what}",
    }, """note pieces.[].name lines.[].short lines.[].title lines.[].far lines.[].means lines.[].check lines.[].readings.[].what lines.[].readings.[].now
        lines.[].readings.[].should lines.[].readings.[].measured lines.[].readings.[].known lines.[].readings.[].ruler.label lines.[].rulers.[].label
        changes.[].name changes.[].now changes.[].ford changes.[].effect unchanged.[].name unchanged.[].why straight.[].what straight.[].now
        straight.[].should straight.[].measured straight.[].known straight.[].ruler.label gaps.[].what gaps.[].how"""),
    "noise": (PRIVATE / "noise/noise.json", {"noises.[]": "Noise in the recordings: {name}"}, """noises.[].name noises.[].description
        noises.[].candidates.[] noises.[].wouldConfirm noises.[].evidence.[] noises.[].position.words noises.[].microphones.[].name noises.[].source.name"""),
    "microphones": (PRIVATE / "noise/mics.json", {}, "places.[].name places.[].when places.[].note"),
    # The scanned books, which are only there as well. Headings and parts have their Spanish beside them.
    "workshop-manual": (PRIVATE / "books/workshop.json", {"pages.*": "Page {key} of the workshop manual"}, BOOK),
    "owners-manual": (PRIVATE / "books/owner.json", {"pages.*": "Page {key} of the owner's manual"}, BOOK),
    "catalogue": (PRIVATE / "books/parts.json", {}, "chapters.* texts.[]"),
}
OWN = ("mine", "alignment", "noise", "microphones", "workshop-manual", "owners-manual", "catalogue", "own-names", "fords", "pictures")
NAMES = ("names", "own-names")  # the second for what is only on the owner's car
APP = "app"
SAID = re.compile(r"(?<![\w.$])t\(\s*(?:'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\$]|\\.)*)`)")  # as in web/plugins/words.ts
# Files that have names but no other texts
NAMED = [folder / f"models/{name}.json" for folder in (PUBLISHED, PRIVATE) for name in ("models", "apart")]
NAMED += [file for file in sorted([*SITE.glob("cars/*/models/models.json"), *SITE.glob("cars/*/models/sold/models.json")]) if file not in NAMED]

KEPT = re.compile(r"https?://\S+|\{\w+\}|\b(?=[A-Z0-9/-]*\d)(?=[A-Z0-9/-]*[A-Z])[A-Z0-9]+(?:[-/][A-Z0-9]+)+\b")  # addresses, {words}, Ford's numbers
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
UNITS = re.compile(r"\b(?:[mck]?m[³²]?|[mk]?V|DC|AC|A|Ah|k?W|N·?m|kgf?·?m|lb-ft|kgf?/cm²|psi|bar|kPa|inHg|rpm|°?C|h?p|CV|k?g|m?l|ohms?|x|M\d+|SAE)\b")
ENGINE = re.compile(r"(?:1\.[36]|2\.[03])(?:, .*| \d{4}.*)?")
QUOTED = re.compile(r"“([^”]+)”")
# What gives away English, Spanish from Spain, and usted or tú
STRANGE = re.compile(
    r"\b(the|and|with|from|your|are|gasolina|coche|culata|maletero|usted|tienes|puedes|debes|quieres|haz|pon|comprueba|compruebe|revise|verifique"
    r"|coloque|retire|gire|afloje|apriete|mida|limpie|asegúrate|asegúrese|salpicadero|parachoques|ordenador|vuestro|conducir|capó|luces? cortas?)\b", re.I)


def read(file):
    return json.loads(file.read_text()) if file.exists() else {}


def write(file, data, **how):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, ensure_ascii=False, **how))


def memory(name):
    return (MINE if name in OWN else ROOT) / f"lang/es/{name.removeprefix('own-')}.json"


def spanish(*sets):
    """Everything that has been translated so far."""
    known = {}
    for name in sets or (*SETS, APP, *NAMES):
        known |= read(memory(name))
    return known


def walk(thing, meet, path=()):
    """Shows `meet` every table, list and text in the order of the file, each with its path, and puts there what it makes of a text."""
    if isinstance(thing, str):
        return meet(thing, path)
    meet(thing, path)
    if isinstance(thing, dict):
        return {key: walk(value, meet, (*path, key)) for key, value in thing.items()}
    return [walk(value, meet, (*path, f"[{index}]")) for index, value in enumerate(thing)] if isinstance(thing, list) else thing


def fits(path, patterns):
    """The first pattern that a path has."""
    def fit(one, step):
        return one in ("*", step) or one == "[]" and step.startswith("[")
    return next((pattern for pattern in patterns if len(pattern) == len(path) and all(map(fit, pattern, path))), None)


def texts_of(name):
    """The texts of a set of data, each with the heads above it, in their order: [(heads, what it is, text)]."""
    if name == APP:
        files = sorted(file for file in (ROOT / "web/src").rglob("*.ts*") if file.parent.name != "lang")
        return [([f"In {file.relative_to(ROOT / 'web/src')}"], "", re.sub(r"\\(.)", r"\1", "".join(found)))
                for file in files for found in SAID.findall(file.read_text())]
    file, heads, texts = SETS[name]
    heads = {tuple(path.split(".")): words for path, words in heads.items()}
    texts = [tuple(path.split(".")) for path in texts.split()]
    found, above = [], []

    def meet(thing, path):
        if isinstance(thing, str):
            if fits(path, texts) and wordy(thing):
                found.append(([words for head, words in above if path[:len(head)] == head], next(step for step in reversed(path) if not step.startswith("[")), thing))
        elif head := fits(path, heads):
            while above and len(above[-1][0]) >= len(path):
                above.pop()
            above.append((path, heads[head].format_map({"es": "", "years": "", "key": path[-1], **{key: value for key, value in thing.items() if isinstance(value, str)}})))
        return thing

    walk(read(file), meet)
    return found


def named(data, known):
    """The same data with better Spanish names. An assembly gets its Spanish name here, too."""
    def better(thing):
        if isinstance(thing, dict):
            if isinstance(thing.get("name"), str) and ("es" in thing or "plan" in thing) and thing["name"] in known:
                thing = {**thing, "es": known[thing["name"]]}
            return {key: better(value) for key, value in thing.items()}
        return [better(value) for value in thing] if isinstance(thing, list) else thing
    return better(data)


def fords(data, known):
    """The parts that Ford fitted where the owner's car has something else, with the Spanish beside the English."""
    if "fords" in data:
        data["fords"]["parts"] = [{**part, "es": known[part["name"]], "source_es": known[part["source"]]} for part in data["fords"]["parts"]]
    return data


def draw():
    """The drawings of what the recordings show, once more with Spanish words."""
    known = read(memory("pictures"))
    for file in (PRIVATE / "guide/findings").glob("*.svg"):
        if ".es" not in file.suffixes:
            file.with_suffix(".es.svg").write_text(re.sub(r"(<text[^>]*>)([^<]*)", lambda found: found[1] + (known.get(found[2]) or found[2].replace(".", ",")), file.read_text()))


def publish():
    names, known = spanish(*NAMES), spanish()
    for file in [*NAMED, *(file for file, *_ in SETS.values())]:
        if file.exists():
            old = read(file)
            if (new := fords(named(old, names), read(memory("fords")))) != old:
                write(file, new, separators=(",", ":"))
    for name, (file, _, texts) in SETS.items():
        if not file.exists():
            continue
        texts, missing = [tuple(path.split(".")) for path in texts.split()], set()

        def meet(thing, path):
            if not isinstance(thing, str) or not fits(path, texts):
                return thing
            if thing not in known and wordy(thing):
                missing.add(thing)
            return known.get(thing) or figures(thing)

        write(file.with_suffix(".es.json"), walk(read(file), meet), separators=(",", ":"))
        print(f"{name}: " + (f"{len(missing)} texts have no Spanish yet" if missing else "all in Spanish"))
    draw()
    if missing := {text for _, _, text in texts_of(APP)} - read(memory(APP)).keys():
        print(f"{APP}: {len(missing)} texts have no Spanish yet")


def wordy(text):
    """Whether there is more in a text than numbers, figures and their units."""
    return re.search(r"[A-Za-z]", UNITS.sub("", KEPT.sub("", text)))


def figures(text):
    """A text without words, with the signs in its figures as in Spanish. An engine keeps its point: that is its name."""
    return text if wordy(text) or ENGINE.fullmatch(text) else re.sub(r"(?<=\d)\.(?=\d)", ",", re.sub(r"(?<=\d),(?=\d{3})", "", text))


def ask(folder):
    """What is missing, with what it belongs to written above it."""
    folder.mkdir(parents=True, exist_ok=True)
    known, titles = spanish(), names_now()
    for name in (*SETS, APP):
        if name == APP:
            known = read(memory(APP))  # a word on a button need not be the same as in the data
        asked, pages, page, size, last = set(), [], [], 0, []
        for heads, what, text in texts_of(name):
            if text in known or text in asked:
                continue
            asked.add(text)
            if size > WORDS and (heads[:1] != last[:1] or not heads):
                pages.append(page)
                page, size, last = [], 0, []
            for depth, head in enumerate(heads):
                if last[:depth + 1] != heads[:depth + 1]:
                    page.append(f"\n{'#' * (depth + 1)} {head}")
            last = heads
            page.append((what, text))
            size += len(text.split())
        for number, page in enumerate([*pages, page] if page else pages, 1):
            lines, count = [], 0
            for line in page:
                if isinstance(line, tuple):
                    count += 1
                    line = f"{count} {line[0]}".rstrip() + f" | {line[1]}"
                lines.append(line)
            quoted = {title: titles.get(title) or known.get(title) for line in page if isinstance(line, tuple) for title in QUOTED.findall(line[1])}
            head = [f"“{title}” is “{es}”" for title, es in quoted.items() if es]
            (folder / f"{name}-{number:02}.en.txt").write_text("\n".join([*head, *lines]) + "\n")
            print(f"{name}-{number:02}: {count} texts, {sum(len(line[1].split()) for line in page if isinstance(line, tuple))} words")


def names_now(everyones=False):
    """Every name that has a Spanish one beside it, or should have: {English: Spanish}. Or only those that everybody may see."""
    found, better = {}, spanish(*NAMES)

    def meet(thing, _):
        if isinstance(thing, dict) and isinstance(thing.get("name"), str) and ("es" in thing or "plan" in thing):
            found.setdefault(thing["name"], better.get(thing["name"]) or thing.get("es") or "")
        return thing

    for file in [*(file for file, *_ in SETS.values()), *NAMED]:
        if file.exists() and not (everyones and PRIVATE in file.parents):
            walk(read(file), meet)
    return found


def ask_names(folder):
    folder.mkdir(parents=True, exist_ok=True)
    lines = [f"{number} | {name} | {es}" for number, (name, es) in enumerate(names_now().items(), 1)]
    (folder / "names-01.en.txt").write_text("\n".join(lines) + "\n")
    print(f"{len(lines)} names")


def plain_numbers(text, thousands):
    """The figures in a text, however they are written."""
    return Counter(re.sub(rf"\{thousands}(?=\d{{3}}(?!\d))", "", number).replace(",", ".") for number in NUMBER.findall(text))


def doubts(english, answer, titles):
    """Why a translation can't be right as it stands."""
    if plain_numbers(english, ",") != plain_numbers(re.sub(r"\b([12])\.([0-9])\b(?=[ ,.;:)]|$)", r"\1.\2", answer), "."):
        yield f"figures {sorted(plain_numbers(english, ','))} became {sorted(plain_numbers(answer, '.'))}"
    for kept in KEPT.findall(english):
        if kept.rstrip(".,;)") not in answer:
            yield f"{kept} is gone"
    for title in QUOTED.findall(english):
        if titles.get(title) and f"“{titles[title]}”" not in answer:
            yield f"“{title}” is “{titles[title]}”"
    for word in STRANGE.findall(answer):
        yield f"“{word}”"
    if len(english) > 40 and not 0.55 < len(answer) / len(english) < 1.75:
        yield "much shorter or longer than the English"
    if english[0].isupper() and answer[0].islower():
        yield "no capital"
    if english.endswith(".") != answer.endswith("."):
        yield "full stop"


def take(files, keep=True):
    """Reads answers, a line for each: "12 | Bomba de agua". With "12 ! | ..." someone vouches for it against the checks."""
    titles = names_now() | spanish()
    for file in files:
        name = file.name.rsplit("-", 1)[0]
        asked = {}
        for line in file.with_name(file.name.replace(".es.txt", ".en.txt")).read_text().splitlines():
            if found := re.match(r"(\d+)(?: \S+)? \| (.*)", line):
                asked[found[1]] = found[2].split(" | ")[0] if name == "names" else found[2]
        known, answers, refused = read(memory(name)), {}, 0
        for line in file.read_text().splitlines():
            if not (found := re.match(r"(\d+)(?: [^\s!]\S*)?( !)? \| (.*\S)", line)):
                if line.strip() and not line.startswith("#"):
                    print(f"  {file.name}: what is this? {line[:80]}")
                continue
            number, checked, answer = found.groups()
            if number not in asked:
                print(f"  {file.name} {number}: nobody asked for that")
                continue
            answers[number] = answer
            if not checked and (wrong := list(doubts(asked[number], answer, titles if name != "names" else {}))):
                refused += 1
                print(f"  {file.name} {number}: {'; '.join(wrong)}\n    {asked[number]}\n    {answer}")
                continue
            known[asked[number]] = answer
        if name != "names" and (left := [number for number in asked if number not in answers]):
            print(f"  {file.name}: no answer to {', '.join(left[:20])}{' ...' if len(left) > 20 else ''}")
        if not keep:
            print(f"{file.name}: {len(answers) - refused} of {len(asked)} are fine")
            continue
        if name == "names":
            everyones = names_now(everyones=True)
            own = {english: known.pop(english) for english in list(known) if english not in everyones}
            write(memory("own-names"), read(memory("own-names")) | own, indent=1)
        order = {text: place for place, (_, _, text) in enumerate(texts_of(name))} if name in (*SETS, APP) else {}
        write(memory(name), dict(sorted(known.items(), key=lambda entry: order.get(entry[0], len(order)))), indent=1)
        print(f"{file.name}: {len(answers) - refused} taken, {refused} to look at again")


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--ask", type=Path, metavar="FOLDER")
    options.add_argument("--names", type=Path, metavar="FOLDER")
    options.add_argument("--check", type=Path, nargs="+", metavar="FILE")
    options.add_argument("--take", type=Path, nargs="+", metavar="FILE")
    chosen = options.parse_args()
    if chosen.ask:
        ask(chosen.ask)
    elif chosen.names:
        ask_names(chosen.names)
    elif chosen.check:
        take(chosen.check, keep=False)
    elif chosen.take:
        take(chosen.take)
    else:
        publish()
