"""tools/heavy blender -b -t 3 --factory-startup --python-exit-code 1 --python cars/1975-gt-coupe/models/body/build.py"""

import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import measurements as M

sys.path.insert(1, str(M.SHARED))
import numpy as np
import shell as S

# Use the measured skin at every glazing seat. Altering only the shoulder
# spline also moves the quarter-window seal because both use the same field.
import runpy
from types import SimpleNamespace

try:
    sys.modules["measurements"] = SimpleNamespace(**runpy.run_path(str(M.SHARED / "measurements.py")))
    original_lower = runpy.run_path(str(M.SHARED / "shell.py"))["lower"]
finally:
    sys.modules["measurements"] = M

early_lower = S.lower


def lower(p, with_flare=True):
    y, z = p[..., 1], p[..., 2]
    y0, y1, z0, z1, blend = M.GLASS_SEAT
    w = (
        S.smooth_step((y - y0) / (y1 - y0))
        * S.smooth_step((z - z0 + blend) / blend)
        * S.smooth_step((z1 + blend - z) / blend)
    )
    early = early_lower(p, with_flare)
    if not np.any(w):
        return early
    return early * (1 - w) + original_lower(p, with_flare) * w


S.lower = lower

import front

front.install()
import car, fittings as F, parts, build_body as export
from mesh import Part
import json


# [p] AR10, [g] embossing size and black inset depth
def badges():
    p = Part()
    for x, y, text, w in ((-0.49, 0.808, "TAUNUS", 0.235), (-0.596, 0.759, "GT", 0.075)):
        F.letters(p, "chrome", text, lambda uv: F.tail(uv * [-1, 1] + [x, y]), w, 0.026, 0.006, 0.002)
    return p.lathe("chrome", [(0.016, 0), (0.016, 0.011), (0, 0.011)], 20, (0, 0.69, -2.208), (0, 0, -1))


def blackout():
    p = Part()
    x = np.linspace(0.675, -0.675, 45)
    rows = [S.from_back(x, y) - [0, 0, 0.0016] for y in np.linspace(0.625, 0.857, 51)]
    return p.loft("trim", rows, False)


# [g] four matching tyres, simplified circumferential grooves
def tread(p, formula, centre):
    for a, b in [(-0.069, -0.044), (-0.04, -0.015), (-0.011, 0.011), (0.015, 0.04), (0.044, 0.069)]:
        r = lambda s: M.TYRE_R - 0.95 * s * s
        p.lathe(
            "tyre",
            [(r(a) - 0.008, centre + a), (r(a), centre + a), (r(b), centre + b), (r(b) - 0.008, centre + b)],
            64,
        )


F.tread, F.sidewall = tread, lambda *args: None
F.boot_badges = badges
nodes = car.build()
table = parts.table()
for name in ("passenger-door-mirror", "exhaust-tip"):
    del nodes[name], table[name]
nodes["rear-plate"].parent = None
table["rear-plate"].pop("parent", None)
for k, n in nodes.items():
    row = table[k]
    if k.startswith(("roof", "windscreen", "rear-window", "rear-side-window", "drip-rail")) or k.endswith("-window"):
        continue
    row.update(
        exact="estimated",
        source="[g] Adapted from measured 1983 coupé. [d] Ford 13, [p] AR10,71 and EU06. See measurements.py.",
        catalogue=[],
    )
    if k.startswith("fog-lamp"):
        row.update(name="Driving lamp, " + k.split("-")[-1], material="clear glass", catalogue=[parts.ref(201, 11)])
    if k.startswith("wheel-") and "nuts" not in k:
        row.update(name="Pressed sports wheel", es="Llanta deportiva", material="steel")
    if k.startswith("tyre-"):
        row.update(name="Tyre", es="Neumático", material="rubber")
    if k.endswith("rear-right") and k.startswith(("wheel", "tyre")):
        other = k.replace("rear-right", "rear-left")
        n.part, n.like = nodes[other].part, nodes[other].like


def extra(key, p, versions, en, es, parent=None, material="trim"):
    nodes[key] = car.Node(p, parent)
    table[key] = parts.one(
        en, es, material, "estimated", "[p] AR00,10,71. [g] dimensions", [0, 0.16, 0], 1, parent=parent, id=key
    )
    table[key]["versions"] = versions


table["grille"].update(versions=["gt"], catalogue=[parts.ref(27, 3)])
for trim in ["gt-sp", "gxl"]:
    extra("grille-" + trim, front.grille(trim), [trim], "Grille " + trim, "Parrilla " + trim)
extra("tail-blackout", blackout(), ["gt", "gt-sp"], "Satin black tail panel", "Panel negro satinado", "boot-lid")
table["boot-badges"]["versions"] = ["gt", "gt-sp"]
# [p] AR71 wing script and bright sports wheel finish
for hand, way in (("left", -1), ("right", 1)):  # written backwards for the right, before it is mirrored
    p = Part()
    F.letters(p, "chrome", "SP", lambda uv: F.beside(uv * [way, 1] + [0.786, 0.667]), 0.067, 0.028, 0.003, 0.002)
    extra("sp-" + hand, p if hand == "left" else p.mirrored(), ["gt-sp"], "SP emblem", "Emblema SP")
for k in list(nodes):
    if k.startswith("wheel-") and "nuts" not in k:
        wheel = nodes[k].part
        if "alloy" in wheel.faces:
            wheel.faces["steel"] = wheel.faces.pop("alloy")
        table[k]["versions"] = ["gt", "gxl"]
        bright = Part().extend(wheel)
        bright.faces.setdefault("chrome", []).extend(bright.faces.pop("steel"))
        bright.faces["trim"] = bright.faces.pop("alloy-dark")
        extra(k + "-sp", bright, ["gt-sp"], "Chrome sports wheel", "Llanta cromada", material="chrome")
        nodes[k + "-sp"].turn, nodes[k + "-sp"].at = nodes[k].turn, nodes[k].at
        nodes[k + "-sp"].like = "wheel-front-left-sp"
        # Hardware belongs to both finishes.
        nuts = nodes[k.replace("wheel-", "wheel-nuts-")]
        nuts.parent, nuts.at, nuts.turn = None, nodes[k].at, nodes[k].turn
        table[k.replace("wheel-", "wheel-nuts-")].pop("parent", None)

# [p] AR10, EU06, [c] p27. The 1975 GXL with optional driving lamps.
for hand in ["left", "right"]:
    table["fog-lamp-" + hand]["versions"] = ["gt", "gt-sp", "gxl"]
    table["headlamp-" + hand]["catalogue"] = [parts.ref(201, 1)]
    table["indicator-" + hand]["catalogue"] = [parts.ref(205, 1)]
    table["tail-lamp-" + hand]["catalogue"] = [parts.ref(205, 8)]
# [g] estimated raised shield and bright perimeter below the shoulder
shield = Part()
rim = F.rect(0.75, 0.797, 0.624, 0.68, 0.008)
F.frame(shield, "chrome", rim, F.beside, 0.005, 0.006, 0.003)
shield.dome("trim", F.shrink(rim, 0.004), F.beside, lift=0.003, bulge=0.003)
for hand in ["left", "right"]:
    extra(
        "wing-shield-" + hand,
        shield if hand == "left" else shield.mirrored(),
        ["gt", "gxl"],
        "Engine shield",
        "Escudo del motor",
    )
# [p] AR10, EU05 bright trim between the vertical lamps
for y in (0.627, 0.854):
    x = np.linspace(-0.678, 0.678, 41)
    nodes["tail-blackout"].part.tube("chrome", S.from_back(x, y) - [0, 0, 0.003], 0.003, 6)

# [p] AR00,10,71 and [c] p27. [g] scripts and guard edges.
import lettering

lettering.LETTERS["X"] = [
    [(0, 0), (3, 0), (5, 3), (7, 0), (10, 0), (6.5, 5), (10, 10), (7, 10), (5, 7), (3, 10), (0, 10), (3.5, 5)]
]
saloon = Part()
for text, x, y, width in [("TAUNUS", -0.49, 0.808, 0.235), ("GXL", -0.58, 0.759, 0.09)]:
    F.letters(saloon, "chrome", text, lambda uv: F.tail(uv * [-1, 1] + [x, y]), width, 0.026, 0.004, 0.002)
extra("boot-badges-gxl", saloon, ["gxl"], "GXL badges", "Emblemas GXL", "boot-lid", "chrome")
for end, guard in [("front", M.OVERRIDER_FRONT), ("rear", M.OVERRIDER_REAR)]:
    centres, width, face, low, high = guard
    sign = 1 if end == "front" else -1
    edge = Part()
    for at in centres:
        for side in [-1, 1]:
            x = at + side * width / 2
            edge.tube(
                "chrome",
                [
                    (x, low + 0.024, face - sign * 0.01),
                    (x, high - 0.016, face - sign * 0.01),
                    (x, high - 0.006, face - sign * 0.025),
                ],
                0.003,
                6,
            )
    extra(
        end + "-guard-trim", edge, ["gt", "gxl"], "Bright guard edges", "Bordes cromados de uñas", material="chrome"
    )

# Check supplied vertex normals against triangle winding before export.
for node in nodes.values():
    for blocks in node.part.faces.values():
        for points, normals, tri in blocks:
            assert np.isfinite(points).all() and np.isfinite(normals).all()
            a, b, c = points[tri].transpose(1, 0, 2)
            flipped = (np.cross(b - a, c - a) * normals[tri].sum(1)).sum(1) < 0
            tri[flipped] = tri[flipped, ::-1]

export.main(here / "coupe.glb", lambda: nodes, lambda: table, 300000)
table["tail-blackout"]["lift"] = [0, 0, -0.0025]  # the website moves it off the lid that it lies on
(here / "body.json").write_text(json.dumps(dict(parts=table, stripes=M.STRIPES), indent=2, ensure_ascii=False) + "\n")
