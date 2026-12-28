"""Run with tools/heavy blender -b --factory-startup --python-exit-code 1 --python <this file>."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measurements as M

sys.path[:0] = list(map(str, (M.SHARED, M.EARLY, M.FOUR)))
import numpy as np
import front

front.install()
import build_body as exporter
import car, fittings as F, parts, saloon, mesh


# [p] EU03/04. Keep the same sampled opening for each seal and pane.
def corners(points, radius, steps):
    for window, radii in zip(M.WINDOWS, M.RADII):
        if points is window:
            return mesh.rounded(points, radii, steps)
    return mesh.rounded(points, radius, steps)


saloon.rounded = corners
saloon.GHIA = ["gxl"]
saloon.BADGES = M.BADGES  # [c] 96 [g] widths
saloon.LETTERS["X"] = [
    [(0, 0), (3, 0), (5, 3), (7, 0), (10, 0), (6.5, 5), (10, 10), (7, 10), (5, 7), (3, 10), (0, 10), (3.5, 5)]
]


# [p] EU05 and AR06 [g] script size
def script():
    part = mesh.Part()
    F.letters(part, "chrome", "TAUNUS", lambda uv: F.tail(uv * [-1, 1] + M.NAMEPLATE[0]), *M.NAMEPLATE[1])
    return part


F.boot_badges = script
F.grille = lambda: front.grille("gxl")
nodes = saloon.build()
table = saloon.metadata()
for name in (
    "vinyl-roof",
    "rear-air-extractor-left",
    "rear-air-extractor-right",
    "passenger-door-mirror",
    "exhaust-tip",
):
    del nodes[name], table[name]
nodes["rear-plate"].parent = None
table["rear-plate"].pop("parent", None)
for key, info in table.items():
    info.update(
        exact="estimated", source="[d] Ford AR06, [p] EU03–05, [g] adapted shared skin. See measurements.py."
    )
    if key.startswith("steel-wheel-"):
        info["id"] = "hubcap" if key.endswith("-cap") else "wheel"
    if key.startswith("boot-badge-"):
        info["id"] = "boot-badge"
    if "moulding" in key:
        info["versions"] = ["gxl"]
    if key.startswith("wheel-") and "nuts" not in key:
        info.update(name="Pressed sports wheel", es="Llanta deportiva", material="steel")
        faces = nodes[key].part.faces
        if "alloy" in faces:
            faces["steel"] = faces.pop("alloy")
    if key.startswith(("wheel-nuts-", "tyre-")) and key.endswith("rear-right"):
        other = nodes[key.replace("right", "left")]
        nodes[key].part, nodes[key].like = other.part, other.like

# [p] AR00, EU04,15 [c] 27,201. L has uninterrupted bars and no driving lights.
table["grille"].update(versions=["gxl"], catalogue=[parts.ref(27, 1)])
driving = M.DRIVING
M.DRIVING = (*driving[:2], 0)
nodes["grille-l"] = car.Node(front.grille("gxl"))
M.DRIVING = driving
table["grille-l"] = dict(table["grille"], versions=["l"])
lamp = front.driving()
for side in ("left", "right"):
    key = "fog-lamp-" + side
    nodes[key] = car.Node(lamp if side == "left" else lamp.mirrored())
    table[key] = dict(
        parts.table()[key],
        versions=["gxl"],
        name="Driving lamp, " + side,
        material="clear glass",
        es="Faro de largo alcance",
        exact="estimated",
        source="[p] AR00 [c] 201 [g] section",
        catalogue=[parts.ref(201, 11)],
    )
    for group, page, fig in (("headlamp", 201, 1), ("indicator", 205, 1), ("tail-lamp", 205, 8)):
        table[group + "-" + side]["catalogue"] = [parts.ref(page, fig)]
table["boot-badge-gxl"]["catalogue"] = [parts.ref(96, 32)]

# [p] EU04 chrome mirror and bright window inserts. [g] section and offset
mirror = nodes["driver-door-mirror"].part.faces
mirror["chrome"] = mirror.pop("trim")
for side, door in (("left", "driver-door"), ("right", "passenger-door")):
    for i, parent in enumerate((door, "rear-door-" + side)):
        edge = saloon.P.side(mesh.rounded(M.WINDOWS[i], M.RADII[i], 7))
        bead = F.bead(mesh.Part(), "chrome", edge, *M.WINDOW_INSERT)
        nodes[parent + "-window"].part.extend(bead if side == "left" else bead.mirrored())
    for panel, run in M.MOULDINGS.items():
        key = panel + "-moulding-" + side
        # [p] AR06 [g] divide the trim at the fuel flap.
        if panel == "rear-fender" and side == "right":
            start, a, b, end = M.FLAP_TRIM
            strip = saloon.strip(run[0], start).extend(saloon.strip(end, run[1]))
            nodes["fuel-flap-moulding"] = car.Node(saloon.strip(a, b).mirrored(), "fuel-flap")
            table["fuel-flap-moulding"] = dict(
                table["front-door-moulding-right"],
                parent="fuel-flap",
                id="fuel-flap-moulding",
                name="Fuel flap moulding",
                es="Moldura de tapa de combustible",
            )
        else:
            strip = saloon.strip(*run)
        parent = door if panel == "front-door" else panel + "-" + side
        nodes[key] = car.Node(strip if side == "left" else strip.mirrored(), parent)
        table[key] = dict(
            table["front-door-moulding-" + side],
            parent=parent,
            id=panel + "-moulding",
            name=panel.replace("-", " ").capitalize() + " moulding, " + side,
            es="Moldura lateral",
            versions=["gxl"],
        )

# [c] p27 fig 11 and [p] EU04. [g] simplified circular insert.
centre, axis = front.face(np.array([[0.0, M.DRIVING[1]]]))
for key in ("grille", "grille-l"):
    emblem = nodes[key].part
    emblem.lathe("chrome", M.GRILLE_RIM, 32, centre[0], axis[0])
    emblem.lathe("trim", M.GRILLE_INSERT, 32, centre[0], axis[0])
    table[key].update(catalogue=[parts.ref(27, 1), parts.ref(27, 11)], material="chrome")

# [c] 94,96 [p] EU05 [g] moulding heights, centre band and lock.
table["front-bumper"]["catalogue"] = [parts.ref(27, n) for n in (16, 17, 18)]
table["rear-bumper"]["catalogue"] = [parts.ref(98, n) for n in (1, 3)]
table["boot-badges"].update(name="Taunus nameplate", es="Placa Taunus", catalogue=[parts.ref(94, 28)])
for side in ("left", "right"):
    table["drip-rail-" + side]["catalogue"] = [parts.ref(104, 12)]
for key, heights, figures, versions in (
    ("boot-mouldings", M.BOOT_TRIM[0], (38, 40), ["l", "gxl"]),
    ("boot-centre-moulding", M.BOOT_TRIM[1], (47,), ["gxl"]),
):
    trim = mesh.Part()
    span, offset, radius = M.BOOT_TRIM_SECTION
    x = np.linspace(-span, span, 48)
    for y in heights:
        trim.tube("chrome", front.S.from_back(x, y) - [0, 0, offset], radius, 8)
    nodes[key] = car.Node(trim, "boot-lid")
    table[key] = parts.one(
        "Boot moulding",
        "Moldura de baúl",
        "chrome",
        "estimated",
        "[c] 96 [p] EU05 [g] section",
        [0, 0, -0.12],
        1,
        [parts.ref(94, n) for n in figures],
        key,
        "boot-lid",
    )
    table[key]["versions"] = versions
nodes["boot-lid"].part.lathe("chrome", M.BOOT_CYLINDER[0], 20, M.BOOT_CYLINDER[1], (0, 0, -1))

for node in nodes.values():
    for blocks in node.part.faces.values():
        for points, normals, tri in blocks:
            assert np.isfinite(points).all() and np.isfinite(normals).all()
            # Test the actual float32 positions for nearly collinear glazing edges.
            a, b, c = points.astype(np.float32).astype(float)[tri].transpose(1, 0, 2)
            flip = (np.cross(b - a, c - a) * normals[tri].sum(1)).sum(1) < 0
            tri[flip] = tri[flip, ::-1]
exporter.main(HERE / "saloon.glb", lambda: nodes, lambda: table, 300_000)
(HERE / "body.json").write_text(
    json.dumps(dict(parts=table, stripes=M.STRIPES), indent=2, ensure_ascii=False) + "\n"
)
