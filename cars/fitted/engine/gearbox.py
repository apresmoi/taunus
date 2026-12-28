"""FOG-Hummer four-speed. Shared clutch, bell, bearings, forks, synchronisers,
first, third, reverse, output shaft, speedometer and mounts come from drivetrain.
consoles.stick already includes the ball and finger below the tunnel.
"""
import importlib.util
import json
import sys
from pathlib import Path

from kit import EARLY, LATE, MEASURED, SP5, Frame, Part, np

DRIVE = MEASURED.parent / "drivetrain"
FOUR = EARLY + tuple(v for v in LATE if v != SP5)
# [manual 149–150] main/lay. [c 321–322] Only the input, second and
# cluster change in 1981. [e] 34/18 * 26/23 gives 2.1353 and retains
# the same sum on both pairs. Ford truncates some printed ratios.
SETS = {
    "early": ((19, 33), (25, 24), (3.358, 1.809, 1.258, 1, 3.365)),
    "late": ((18, 34), (26, 23), (3.652, 2.135, 1.368, 1, 3.66)),
}
CHANGED = ("input-shaft", "gear-second", "layshaft")


def tools_for_box():
    """Load the original parametric tools with their own dimensions. The cabin
    has unrelated modules of the same names. Restore those even on failure."""
    previous = {n: sys.modules.get(n) for n in ("measurements", "shapes")}
    try:
        for name in (*previous, "gearbox"):
            spec = importlib.util.spec_from_file_location(name, DRIVE / (name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name in previous:
                sys.modules[name] = module
            spec.loader.exec_module(module)
        return module
    finally:
        for name, old in previous.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def tail(g):
    # [p four-tail, four-underbody] Taper immediately past the flange.
    # [m] Keep the bored tube, speedo boss, mount and lever socket exactly
    # at the measured stations. [e] End the wide skirt after the rear bearing.
    def taper(points):
        x, y, z = points.T
        start = g.END
        # [e] Reduce the constant section from 36 to 17 mm. A continuous
        # change of station preserves both skins and the flange holes.
        a = [14, 36, 56, 78, 100, 122]
        b = [14, 17, 31, 51, 84, 122]
        delta = np.interp(z - start, a, np.subtract(b, a))
        # Hold the machined speedometer boss fixed.
        weight = np.clip((g.M.SPEEDO_S - z - 18) / 18, 0, 1)
        return np.column_stack((x, y, z + weight * delta))
    return g.extension().warp_batch(taper)


def needles(g):
    # [c 322 figs 27-31] Two rows of 21 rollers. Roller radius [e] to
    # clear its neighbours on the measured 17 mm spindle.
    items = []
    for z in (g.S["layshaft"][0], g.S["layshaft"][1] - 32):
        roller = g.rod(1.43, (10, 0, z + 3), (10, 0, z + 29), 8)
        items.extend(g.around(roller, 21))
        items.extend(g.tube(11.64, 8.65, a, a + 2.4, 32) for a in (z, z + 29.6))
    return g.union(items).translate(g.LAY)


def parts():
    g = tools_for_box()
    m = g.M
    origin, axes = m.gearbox_frame()
    frame = Frame(origin, x=axes[:, 0], z=axes[:, 2])
    info = json.loads((DRIVE / "drivetrain.json").read_text())["parts"]
    # [c 318 figs 14,19] four fasteners. [m] retain upper and lower bosses.
    g.EXT_BOLTS = [g.EXT_BOLTS[0], g.EXT_BOLTS[-1]]
    def make(key, versions, suffix, solid, material, ref, source, name=None):
        meta = info[key]
        return Part(key + "-" + suffix, versions, name or meta["name"], meta["es"],
                    solid, material, source=source, catalogue=[ref], id=meta["id"],
                    group="drivetrain", place=frame, explode=tuple(meta["explode"]))

    cast = "Four-speed case 74BR-7005-D and extension 74BR-7A039-C. Section from manual p.152, proportions from four-bell and four-tail. Measured bell and crossmember interfaces."
    # [c 320] The four-speed has no rear ball race on the cluster.
    plug = g.tube(26.2, m.LAY_PIN_D / 2 + .1, 372, 388, 48).translate(g.LAY)
    yield make("gearbox-case", FOUR, "four", g.case() + plug, "cast iron", (317, 2), cast)
    yield make("gearbox-extension", FOUR, "four", tail(g), "brushed aluminium", (317, 13), cast)
    # [p four-lid] two raised panels divided by a longitudinal pressing.
    lid = g.cover()
    rib = g.box(-5, 5, m.CASE_TOP + 2, m.CASE_TOP + 10, m.BELL + 23, g.END - 23)
    yield make("gearbox-cover", FOUR, "four", lid + rib, "black painted steel",
               (317, 17), "71WG-7211-BB, ten screws. Pressings estimated from four-lid.")
    # [m] End both spindle and cluster at the bearing, no fifth-gear overhang.
    end = m.S["rear bearing"][1]
    pin = g.rod(m.LAY_PIN_D / 2, (0, -g.C, m.BELL + 1), (0, -g.C, end), 28)
    yield make("layshaft-pin", FOUR, "four", pin, "steel", (320, 32), cast)
    bearing = make("layshaft-bearing", FOUR, "four", needles(g), "steel", (320, 30),
                   "Catalogue p.322, 21 needles at each end. Spacers and length estimated.",
                   "Layshaft needle rollers and spacers")
    bearing.es = "Rodillos y espaciadores del eje quíntuple"
    bearing.catalogue.append((320, 31))
    yield bearing
    for era, (drive, second, _) in SETS.items():
        versions = EARLY if era == "early" else FOUR[len(EARLY):]
        m.TEETH.update({"input": drive, "2": second})
        source = ("Manual pp.149–152, 74BR-7003-E." if era == "early" else
                  "80BR-7003-A. Input and second counts inferred from Ford ratios and changed parts on pp.321–322.")
        cluster = g.layshaft() ^ g.box(-60, 60, -140, 0, m.BELL, 371)
        for z in (187, 339):
            cluster -= g.cylinder(11.8, z, z + 32, 40).translate(g.LAY)
        yield make("layshaft", versions, era, cluster, "steel", (320, 35), source,
                   f"Layshaft cluster, {drive[1]}, 29, {second[1]}, 16 and 15 teeth")
        yield make("input-shaft", versions, era, g.input_shaft(), "steel", (320, 2),
                   source, f"Input shaft with fourth gear, {drive[0]} teeth")
        gear = g._loose("2", "2", "2", 1, 18.6, g.BIG12, g.SMALL12, 39)
        yield make("gear-second", versions, era, gear, "steel", (320, 11),
                   source, f"Second gear, {second[0]} teeth")


def motions(era):
    """Retain the measured universal joint geometry, fork travel and reverse swing."""
    d = json.loads((DRIVE / "drivetrain.json").read_text())["motions"]
    (i, l), second, printed = SETS[era]
    pairs = {"1": (29, 15), "2": second, "3": (21, 29), "R": (31, 16)}
    ratio = {k: l * a / (i * b) for k, (a, b) in pairs.items()}
    ratio["4"] = 1.
    def node(key):
        return key + "-" + era if key in CHANGED else key
    d["gears"].pop("5")
    d["gear-lever"]["pattern"] = [["R", "1", "3"], [None, "2", "4"]]
    # [m] Drive.place accepts one swing axis per object. Move the stick
    # and its grip together fore/aft. Gate spacing remains in gear-lever.
    angle = d["gear-lever"]["degrees_fore_and_aft"]
    pitch = {"point": d["gear-lever"]["pivot"], "direction": [1, 0, 0],
             "degrees": {k: angle if k in "13R" else -angle for k in ratio}}
    for part in (("gear-lever-four", "gear-knob-pear", "gear-knob-sp") if era == "early"
                 else ("gear-lever-four", "gear-knob-round")):
        d["swings"][part] = pitch
    d["final-drive"]["ratio"] = 3.31
    d["tooth-counts-from"] = ("Manual pp.149–150. Idler estimated." if era == "early" else
                              "Input and second inferred from 1981 ratios and catalogue pp.321–322. Other pairs from manual pp.149–150. Idler estimated.")
    for k, value in zip("1234R", printed):
        entry = d["gears"][k]
        teeth = [] if k == "4" else [[l, i], *([[18, 16], [31, 18]] if k == "R" else [list(pairs[k])])]
        entry.update(ratio=round(ratio[k], 4), printed=value, teeth=teeth,
                     overall=round(ratio[k] * 3.31, 3), power=list(map(node, entry["power"])))
    output = {"N": 0., **{k: (-1 if k == "R" else 1) / r for k, r in ratio.items()}}
    for key, turn in list(d["turns"].items()):
        del d["turns"][key]
        if "fifth" in key:
            continue
        fixed = {"gear-first": 1 / ratio["1"], "gear-second": 1 / ratio["2"],
                 "gear-third": 1 / ratio["3"], "input-shaft": 1, "layshaft": -i / l,
                 "clutch-disc": 1, "clutch-pressure-plate": 1}
        factor = 1 / 3.31 if turn["axis"] == "rear-axle" else 9 / 14 if key == "speedometer-gear" else 1
        speeds = {k: round(fixed.get(key, speed * factor), 8) for k, speed in output.items()}
        if key == "reverse-idler":
            speeds = {k: round(i / l * 16 / 18, 8) if k == "R" else 0 for k in output}
        d["turns"][node(key)] = dict(axis=turn["axis"], per_crank_turn=speeds)
    # [e] Cage orbital speed with the inner spindle stationary.
    d["turns"]["layshaft-bearing-four"] = dict(axis="layshaft", per_crank_turn={
        k: round(-i / l * 11.43 / 20, 8) for k in output})
    d["slides"] = {k: {gear: v for gear, v in slide.items() if gear != "5"}
                   for k, slide in d["slides"].items() if "fifth" not in k}
    return d


if __name__ == "__main__":
    for period in SETS:
        Path(__file__).with_name(f"gearbox-{period}.json").write_text(json.dumps(motions(period), indent=2) + "\n")
