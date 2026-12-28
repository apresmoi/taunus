"""What Ford fitted to which version, for tools/models.py: cars/fitted/equipment.json says what of the measured car each
version shares, cars/fitted/build.py has made the rest.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FITTED = ROOT / "cars/fitted"
MEASURED = "1983-gt-coupe"
OWN = "own"  # the name of the measured car as it is, among the versions of its body
EQUIPMENT = json.loads((FITTED / "equipment.json").read_text())
LOOKS = json.loads((FITTED / "looks.json").read_text())
# The versions of each body, as the parts of its bodywork name them. The same as in cars/fitted/kit.py
VERSIONS = {"1974-gxl-saloon": ("l", "gxl"), "1975-gt-coupe": ("gt", "gt-sp"), "1981-ghia-saloon": ("l", "ghia", "ghia-s"), "1983-gt-coupe": ("gt", "sp", "sp5")}
EARLY, SALOONS = ("1974-gxl-saloon", "1975-gt-coupe"), ("1974-gxl-saloon", "1981-ghia-saloon")


def among(names, car, version):
    """Whether a list of versions as in equipment.json has this one."""
    kinds = {"all", "early" if car in EARLY else "late", "saloons" if car in SALOONS else "coupes", f"{car}/{version}"}
    return bool(kinds & set(names))


def decided(part):
    """Whether equipment.json decides who has a part, given as group/node."""
    return any(re.fullmatch(group, part) for group in EQUIPMENT["groups"])


def having(part, car):
    """The versions of a car that have this part of the measured one."""
    return [version for version in VERSIONS[car] if any(among(rule["in"], car, version) and re.fullmatch(rule["parts"], part) for rule in EQUIPMENT["lent"])]


def looks_by_version(car):
    """What some versions of a car give to lent parts: [{parts, material, versions, finish?, color?}]"""
    found = []
    for look in EQUIPMENT["looks"]:
        if versions := [version for version in VERSIONS[car] if among(look["in"], car, version)]:
            found.append({**{key: value for key, value in look.items() if key != "in"}, "versions": versions})
    return found


def lent_to(car, measured):
    """What a sister of the measured car gets of its cabin, as fits.json says it for everything else: a pattern for what it
    has, one for what it has not, and the versions of each part that not all of them have."""
    lent, kept, some = [], [], {}
    for part in filter(decided, measured):
        versions = having(part, car)
        (lent if versions else kept).append(part)
        if versions and len(versions) < len(VERSIONS[car]):
            some[part] = versions
    return *(f"^({'|'.join(parts)})$" for parts in (lent, kept)), some


def looks_of(group, name, materials):
    """How a part made in cars/fitted looks, by its materials, as in cars/<id>/paint/looks.json."""
    looks = {"*": {"indoors": True}} if group == "inside" else {}
    for pattern, look in LOOKS["looks"].items():
        parts, _, material = pattern.partition(": ")
        if re.fullmatch(parts, name) and material in materials:
            looks[material] = {**looks.get(material, {}), **look}
    return looks
