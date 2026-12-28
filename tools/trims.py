"""The upholstery of docs/family/trims.json, put together: for each version its trims, and for each of these how the
surfaces look that take its colours. `python3 tools/trims.py` checks the file.

A surface is a material of the models, such as "seat cloth" (cars/fitted/kit.py has them all). In a design it has a
cover, one of the palette's colours, and maybe the name of a pattern (web/src/viewer/look/weaves.ts).
"""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "docs/family/trims.json"
COVERS = ("vinyl", "cloth", "leather", "plastic", "rubber", "carpet")
SURFACES = ("seat cover", "seat cloth", "cushion cloth", "seat piping", "headrest", "panel cover", "panel cloth", "panel carpet", "trim plastic", "floor carpet")


def trims():
    """{version: [{code, name, en, years, paints, seats, looks: {surface: {cover, color, cloth, inks}}}]}"""
    about = json.loads(FILE.read_text())
    out = {}
    for version, listed in about["versions"].items():
        out[version] = []
        for trim in listed:
            looks, palette = {}, about["palettes"][trim["palette"]]
            for surface, look in about["designs"][trim["design"]].items():
                cover, colour, *cloth = look.split()
                if surface not in SURFACES or cover not in COVERS or len(cloth) > 1:
                    raise ValueError(f"{trim['design']}, {surface}: {look}")
                looks[surface] = {"cover": cover, "color": palette[colour], **({"cloth": cloth[0]} if cloth else {})}
                if colour == "white":  # the pattern has all the colours
                    looks[surface]["inks"] = palette["inks"]
            out[version].append({**{key: trim[key] for key in ("code", "name", "en", "years")}, "paints": trim.get("paints", []), **({"seats": trim["seats"]} if "seats" in trim else {}), "looks": looks})
        codes = [trim["code"] for trim in listed]
        if len(set(codes)) < len(codes):
            raise ValueError(f"{version} has a code twice")
    return out


if __name__ == "__main__":
    found = trims()
    print(f"{sum(map(len, found.values()))} trims for {len(found)} versions")
