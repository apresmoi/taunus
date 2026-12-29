"""Four-door closures and trim on the shared Taunus skin."""
from copy import deepcopy

import numpy as np

import car
import fittings as F
import measurements as M
import panels as P
import parts
import shell as S
from lettering import LETTERS, letters
from mesh import Edge, Part, SHUT, panel, rounded, side_chart

GHIA = ["ghia", "ghia-s"]
EXTRA = {}
TAGS = {}

# [p,g] Simplified badge lettering and estimated positions from Argentine rear view 14.
BADGES = {"l": ("L", .024), "ghia": ("GHIA", .077), "ghia-s": ("GHIA S", .102)}


def path(line, lo, hi, reverse=False):
    y = P.steps(hi if reverse else lo, lo if reverse else hi)
    return P.side(np.column_stack([line(y), y]))


def top_line(points):
    z = P.steps(points[0][0], points[-1][0], .012)
    return P.side(np.column_stack([z, S.Line(points)(z)]))


def door(rear):
    y = M.DOOR_BOTTOM
    centre = S.Line(M.CENTRE_SHUT)
    if rear:
        front = [(path(centre, y, M.CENTRE_SHUT[-1][0]), SHUT)]
        top = top_line(M.REAR_DOOR_TOP)
        back = path(P.door_rear, y, M.DOOR_REAR[-1][0], True)
    else:
        leading = P.door_front_line()
        front = [(np.vstack([path(P.door_front, y, leading[0, 1])[:1], leading[leading[:, 1] > y]]), SHUT),
                 (P.door_pillar_line(), SHUT)]
        top = top_line(M.FRONT_DOOR_TOP)
        back = path(centre, y, M.CENTRE_SHUT[-1][0], True)
    z = P.steps(back[-1, 2], front[0][0][0, 2], .02)
    bottom = P.side(np.column_stack([z, np.full_like(z, y)]))
    # The lower edges are level and cap the folded skins at the sill.
    outer = [*front, (top, SHUT), (back, SHUT), (bottom, SHUT)]
    window = P.side(rounded(M.WINDOWS[rear], [.012, .017, .017, .012], 7))
    ring = F.ring(window)
    handle = P.side(rounded([(z + M.HANDLE_SHIFT[rear], h) for z, h in M.HANDLE], .014, 4))
    skin = panel(Part(), "paint", side_chart(), [outer, [(ring, F.SHEET)]],
                 lines=P.STEP + P.shoulder_lines(.62, -1.21, above=(), ledge=(.002, .009, .017)),
                 back=.018, back_material="inner",
                 cuts=[[(F.ring(handle), Edge(0, .002, .012, 0))]])
    glass = F.glazing(side_chart(), window, step=.043)
    F.bead(glass, "rubber", window, .013, .006)
    return skin, glass


def handle(rear):
    original, lock = M.HANDLE, M.DOOR_LOCK
    shift = M.HANDLE_SHIFT[rear]
    try:
        M.HANDLE = [(z + shift, y) for z, y in original]
        M.DOOR_LOCK = (lock[0] + shift, lock[1], lock[2])
        return coupe_handle()
    finally:
        M.HANDLE, M.DOOR_LOCK = original, lock


def drip():
    z = P.steps(M.DRIP[0][0], M.DRIP[-1][0], .024)
    line = P.side(np.column_stack([z, S.drip(z)]))
    return F.bead(Part(), "chrome", line, .007, .007, False)


def pillar():
    t = S.Line(M.CENTRE_SHUT)
    route = path(t, .39, 1.288)
    back = route - [.041, 0, 0]
    return Part().loft("inner", [back - [0, 0, .023], back, back + [0, 0, .023]], False)


def strip(z0, z1):
    height, width = M.SIDE_MOULDING
    z = P.steps(z0, z1, .025)
    line = P.side(np.column_stack([z, np.full_like(z, height)]))
    return F.bead(Part(), "trim", line, width, .007, False)


def build():
    # Shared builder keeps node naming, parenting and front-end fabrication.
    P.door_top_line = lambda: top_line(M.DOOR_TOP)
    P.door_rear_line = lambda low: path(P.door_rear, low, M.DOOR_REAR[-1][0], True)
    P.door_frame = pillar
    F.drip_rail = drip
    F.sidewall = lambda part, centre, formula: None
    front, glass = door(False)
    rear, rear_glass = door(True)
    P.door = lambda: front
    F.door_glass = lambda: glass
    F.quarter_window = lambda: Part()
    # The fixed glazing slots in the coupé builder are replaced by the rear door glass.
    front_handle = handle(False)
    F.handle = lambda: front_handle
    nodes = car.build()
    for name in ("rear-side-window-left", "rear-side-window-right", "fog-lamp-left", "fog-lamp-right"):
        del nodes[name]
    LETTERS["H"] = [[(0, 0), (2.5, 0), (2.5, 4), (7.5, 4), (7.5, 0), (10, 0),
                     (10, 10), (7.5, 10), (7.5, 6), (2.5, 6), (2.5, 10), (0, 10)]]
    for version, (label, width) in BADGES.items():
        name = "boot-badge-" + version
        badge = Part()

        def place(uv):
            return F.tail(np.asarray(uv) * [-1, 1] + M.TRIM_BADGE_POSITION)

        letters(badge, "chrome", label, place, width, .015, 0, .0035)
        nodes[name] = car.Node(badge, "boot-lid")
        TAGS[name] = [version]

    TAGS["passenger-door-mirror"] = GHIA
    vinyl = Part()
    for points, normals, triangles in nodes["roof"].part.faces["paint"]:
        keep = ((points[:, 1] >= M.VINYL_EDGE) & (normals[:, 1] > .1))[triangles].all(axis=1)
        vinyl.add("trim", points + normals * M.VINYL_THICKNESS, normals, triangles[keep])
    nodes["vinyl-roof"] = car.Node(vinyl)
    TAGS["vinyl-roof"] = ["vinyl"]  # an option that no version shows by itself

    for side, sign in (("left", 1), ("right", -1)):
        def handed(part):
            return part if sign > 0 else part.mirrored()

        key = "rear-door-" + side
        hinge = car.hinge((sign * .77, .60, -.324), (0, -sign, 0), M.DOOR_OPEN)  # [g] hinge in B-pillar
        nodes[key] = car.Node(handed(rear), hinge=hinge)
        nodes[key + "-window"] = car.Node(handed(rear_glass), key)
        nodes[key + "-handle"] = car.Node(handed(handle(True)), key)

        vent = P.side(M.EXTRACTOR_LINE)
        vent_part = F.bead(Part(), "trim", vent, M.EXTRACTOR_WIDTH, .0045, False)
        nodes["rear-air-extractor-" + side] = car.Node(handed(vent_part))

        for name, run, parent in (
            ("front-door-moulding", (.681, -.322), "driver-door" if sign > 0 else "passenger-door"),
            ("rear-door-moulding", (-.345, -.990), key),
        ):
            child = f"{name}-{side}"
            nodes[child] = car.Node(handed(strip(*run)), parent)
            TAGS[child] = ["l", *GHIA]

    for name in tuple(nodes):
        if name.startswith(("wheel-", "wheel-nuts-")):
            TAGS[name] = GHIA
        if name.startswith("wheel-") and not name.startswith("wheel-nuts-"):
            wheel = nodes[name]
            steel = Part().lathe("steel", M.STEEL_PROFILE[::-1], 64)
            cap = Part().lathe("chrome", M.HUBCAP_PROFILE[::-1], 48)
            key = name.replace("wheel-", "steel-wheel-", 1)
            nodes[key] = car.Node(steel, at=wheel.at, turn=wheel.turn)
            nodes[key + "-cap"] = car.Node(cap, parent=key)
            TAGS[key] = TAGS[key + "-cap"] = ["l"]
    EXTRA.update({name: node for name, node in nodes.items()})
    return nodes


coupe_handle = F.handle


def metadata():
    shared = parts.table()
    result = {}
    catalogue = {
        "roof": [(103, 1)], "vinyl-roof": [(106, 1)], "windscreen": [(44, 1)],
        "rear-window": [(92, 1), (92, 2)], "boot-lid": [(95, 1)],
        "boot-badge-l": [(96, 30)], "boot-badge-ghia": [(96, 33)],
        "boot-badge-ghia-s": [(96, 33)],
    }
    for side, front in (("left", "driver"), ("right", "passenger")):
        catalogue.update({
            f"{front}-door": [(65, 1)], f"{front}-door-window": [(65, 16)],
            f"rear-door-{side}": [(76, 1)], f"rear-door-{side}-window": [(76, 13), (76, 14)],
            f"rear-fender-{side}": [(83, 1)], f"rear-air-extractor-{side}": [(86, 40), (86, 41)],
            f"drip-rail-{side}": [(104, 16), (104, 18)],
        })
    changed = ("roof", "door", "windscreen", "rear-", "boot", "sill", "drip", "steel-wheel", "fuel-flap")
    for name, node in EXTRA.items():
        if name in shared:
            info = deepcopy(shared[name])
        else:
            material = next(iter(node.part.faces))
            info = parts.one(name.replace("-", " ").capitalize(), {
                "window": "Ventanilla trasera",
                "handle": "Manija trasera",
                "moulding": "Moldura lateral",
                "cap": "Taza de rueda",
            }.get(name.split("-")[-1], "Puerta trasera" if name.startswith("rear-door") else "Llanta de acero"),
                material, "estimated", "Ford side view 35 and catalogue, see measurements.py", [.30, 0, 0], 2)
        if name.startswith(changed) or "-door" in name:
            info.update(exact="estimated", source="Ford side view 35, reference 14 and catalogue. See measurements.py.")
        if name.startswith("rear-door-"):
            side = "left" if "-left" in name else "right"
            identifier = name.replace("-" + side, "")
            english, spanish = {
                "rear-door": ("Rear door", "Puerta trasera"),
                "rear-door-window": ("Rear door window", "Ventanilla trasera"),
                "rear-door-handle": ("Rear door handle", "Manija trasera"),
                "rear-door-moulding": ("Rear door moulding", "Moldura de puerta trasera"),
            }[identifier]
            info.update(name=f"{english}, {side}", es=f"{spanish} {'izquierda' if side == 'left' else 'derecha'}", id=identifier,
                        explode=[.30 if side == "left" else -.30, 0, 0])
        if name in catalogue:
            info["catalogue"] = [parts.ref(page, figure) for page, figure in catalogue[name]]
        if name.startswith("rear-air-extractor"):
            info.update(name="Rear pillar air extractor", es="Rejilla de extracción trasera")
        if name == "vinyl-roof":
            info.update(name="Optional vinyl roof covering", lift=[0, 0.003, 0], es="Cubierta de techo de vinilo opcional")
        if name.startswith("boot-badge-"):
            info.update(name="Trim emblem", es="Emblema de versión")
        if name.startswith("steel-wheel-"):
            info["id"] = "hubcap" if name.endswith("-cap") else "wheel"
            if not node.parent:
                info["like"] = name.removeprefix("steel-")
        if node.parent:
            info["parent"] = node.parent
        if name in TAGS:
            info["versions"] = TAGS[name]
        result[name] = info
    return result
