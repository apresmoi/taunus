"""Ancillaries around the radiator. All coordinates in car mm except the pulley."""

from covers import A, ENGINE
from kit import (
    as_solid,
    carried,
    EARLY,
    GT75,
    GXL,
    L74,
    L81,
    SP5,
    SP79,
    VERSIONS,
    Frame,
    Part,
    at,
    box,
    cylinder,
    disc,
    hexagon,
    loft,
    merge,
    np,
    outline,
    plate,
    rect,
    rod,
    slot,
    smooth,
    sweep,
    tube,
    turned,
)

BASIC = (*EARLY, L81)
BEFORE_83 = tuple(v for v in VERSIONS if v != SP5)
UP = (0, 1, 0)
BLACK = "black painted steel"


def pulley():
    # [m accessories/belts.py] Keep the back, key, bolt seat and groove of
    # the measured fan-belt. The two unused front grooves disappear [c 260].
    c, z = A["CRANK_PULLEY"], A["PLANE_FAN"][0]
    r, rear, seat = c["r"], c["rear"], c["seat"]
    wheel = turned(
        [
            (c["bore"], c["hub_rear"]),
            (27, c["hub_rear"]),
            (27, rear),
            (r - 2, rear),
            (r, rear + 2),
            (r, z - 5.35),
            (r - 9.5, z - 2.7),
            (r - 9.5, z + 2.7),
            (r, z + 5.35),
            (r, z + 8),
            (r - 2, z + 10),
            (65, z + 10),
            (62, z + 8),
            (61, 317),
            (35, 317),
            (30.5, seat),
            (7.6, seat),
            (7.6, seat - 1),
            (c["bore"], seat - 1),
        ],
        64,
    )
    return wheel - box(-2.6, 2.6, 0, 20.8, 280, seat - 1)


def battery():
    # [m] Match both cable clamps, lid tilt and tray. Same post separation
    # for both ratings [e]. Six removable vent plugs [p bay-gxl-1974-overhead].
    rim = Frame((-409.5, 744, 1557), x=(1, -0.0155, 0), z=(0, -0.025, 1))
    case = plate(rect(-81.5, 81.5, -114, 114, 6), -166, -4, 2, 2)
    foot = plate(rect(-87, 87, -111, 111, 5), -166, -154, 3)
    lid = plate(rect(-87.5, 87.5, -121, 121, 7), -8, 0, 2)
    step = plate(rect(-84, 84, -118, 118, 5), 0, 11, 2)
    for s in (-1, 1):
        step -= box(19, 90, 92 * s - 32, 92 * s + 32, -1, 12)

    def tilt(shape):
        return rim.put(at(shape, (0, 0, 0), UP))

    plugs = []
    for z in (-95, -59, -23, 23, 59, 95):
        plug = cylinder(14, 11, 13, 24) + cylinder(12, 13, 18, 16, 1)
        plugs.append((plug - box(-9, 9, -1.5, 1.5, 16, 19)).translate((-19, z, 0)))
    posts = [rod((x, 739, z), (x, y, z), 9.6, 24, 8.7) for x, y, z in A["BATTERY"]["posts"]]
    return {
        "black plastic": tilt(merge(case, foot, lid, step)),
        "steel": merge(*posts),
        "dark grey plastic": tilt(merge(*plugs)),
    }


def hold_down():
    # [c 35-37,198] Folded channel, hooked rods and nuts [e].
    pieces = [box(-509, -310, 755, 759, 1545, 1569, 1)]
    for z in (1545, 1567):
        pieces.append(box(-496, -323, 758, 766, z, z + 2))
    for x in (-505, -314):
        pieces.extend(
            [
                tube([(x, 770, 1557), (x, 576, 1557), (x, 571, 1557), (x + 5, 570, 1557)], 2.8),
                at(hexagon(10, 0, 6), (x, 759, 1557), UP),
            ]
        )
    return merge(*pieces)


def washer():
    # [p bay-gxl-1974-overhead, bay-gt-1975-front] Blow moulding [e].
    # [m] Keep the pump, filler and the wing bracket at the measured stations.
    rows = []
    for y, w, d in (
        (661, 35, 64),
        (665, 43, 73),
        (675, 47, 78),
        (794, 47, 78),
        (811, 45, 75),
        (825, 39, 68),
        (831, 30, 54),
        (833, 22, 38),
    ):
        contour = rect(-w, w, -d, d, 14, 5).to_polygons()[0]
        rows.append([(x - 499, y, z + 1290.5) for x, z in contour])
    tank = as_solid(loft(rows)) - box(-485, -440, 655, 780, 1253, 1301, 4)
    neck = rod((-499, 830, 1290.5), (-499, 842, 1290.5), 17, 32)
    strap = sweep(
        [(-1, -21), (1, -21), (1, 21), (-1, 21)],
        [
            (-497, 660, 1290),
            (-544, 660, 1290),
            (-548, 665, 1290),
            (-548, 784, 1290),
            (-553, 790, 1290),
            (-594, 790, 1290),
        ],
        hint=(0, 0, 1),
    )
    seam = plate(rect(-48, 48, -79, 79, 15), 0, 2)
    seam = at(seam, (-499, 791, 1290.5), UP)
    return {"white vinyl": tank + neck + seam, BLACK: merge(strap, rod((-583, 785, 1290), (-583, 795, 1290), 6))}


def overflow():
    # [m] Neck spigot to the outer edge of the tank. Leave the tail open [e].
    path = smooth(
        [(119, 771, 1739), (169, 781, 1740), (224, 769, 1750), (271, 747, 1754), (283, 693, 1750), (286, 585, 1750)], 8
    )
    a = np.arange(12) * np.pi / 6
    # Sweep a closed annular section, including the two cut ends.
    u, v = carried(path, fixed=False)
    ring = u[:, None, :] * np.cos(a)[None, :, None] + v[:, None, :] * np.sin(a)[None, :, None]
    rows = [path[:, None, :] + r * ring for r in (5, 3.5)]
    return loft(np.concatenate((rows[0], rows[1][::-1])), closed_path=True)


def pressure_cap(early):
    # [c 167-168, p bay-sp-early-chrome-headers] Winged cap. [m] Neck.
    crown = turned(
        [
            (0, -12),
            (27, -12),
            (29, -14),
            (32, -14),
            (33, -11),
            (33, -7),
            (30, -4),
            (23, -3),
            (21, -1),
            (17, -1),
            (16, -2),
            (0, -2),
        ],
        40,
    )
    ears = plate(slot((-34, 0), (34, 0), 6), -12, -8)
    return {
        "polished aluminium": crown + ears,
        "red print" if early else "brushed aluminium": cylinder(16, -2, 0, 32, 0.6),
    }


def shroud(sport):
    # [c 167-168] 78BR-8146-A/B. [m] Fan sweeps Ø400 and radiator leans
    # 3.7 degrees. Lip depth and arch radii estimated from the bay pictures.
    r = 236 if sport else 226
    limit = np.arccos(214 / r)
    arc = np.linspace(limit, np.pi - limit, 45)
    path = [(214, 270), (214, 500), *((r * np.cos(a), 531 + r * np.sin(a)) for a in arc), (-214, 500), (-214, 270)]
    rows = []
    for x, y in path:
        nx, ny = (np.sign(x), 0) if y <= 500 else (x / r, (y - 531) / r)
        rear = (1636 if sport else 1649) + max(0, abs(x) - 105) * 0.22 + max(0, 500 - y) * 0.10
        rows.append(
            [
                (x + nx * d, y + ny * d, z)
                for d, z in ((0, 1705), (0, rear + 3), (1, rear), (5, rear), (5, rear + 3), (2.4, rear + 4), (2.4, 1705))
            ]
        )
    sides = []
    for s in (1, -1):
        flange = outline([(214, 270), (252, 270), (252, 658), (239, 663), (202, 635 if sport else 603), (214, 580)], 3)
        for y in (380, 640):
            flange += rect(243, 271, y - 12, y + 12, 4)
            flange -= disc(4, (259, y), 12)
        side = plate(flange, 1703, 1705)
        sides.append(side if s == 1 else side.mirror((1, 0, 0)))
    return merge(loft(rows), *sides)


def data_plate():
    # [p id-plate-radiator-support] Blank fields. [m] Crossmember at x=-490.
    base = plate(rect(-48, 48, -11, 11, 1.5), 0, 1)
    rivets = [cylinder(2.7, 1, 2.4, 16, 0.6).translate((x, 0, 0)) for x in (-43, 43)]
    return {
        "brushed aluminium": merge(base, *rivets, box(-38, 38, -9, -3, 1.3, 1.7), box(-38, -3, 3, 9, 1.3, 1.7)),
        BLACK: plate(rect(-47, 47, -10, 10, 1), 1, 1.35),
    }


def fuses():
    # [c 198-199] 74BR-14A067-C, five 16 A and four 8 A links.
    # [m] Retain the mounting centres under the common splash guard.
    base = plate(rect(-22, 22, -48, 48, 4), 0, 16, 1)
    hardware = []
    for x, z in A["FUSE_BOX"]["screws"]:
        p = (x - 542, 905 - z, 0)
        base += cylinder(8, 0, 13, 16).translate(p)
        hardware.append(cylinder(4, 13, 17, 16, 1).translate(p))
    for i in range(9):
        y = (i - 4) * 10
        for s in (-1, 1):
            hardware.extend(
                [
                    box(s * 13 - 0.6, s * 13 + 0.6, y - 3, y + 3, 16, 26),
                    box(min(s * 13, s * 25), max(s * 13, s * 25), y - 3, y + 3, 16, 17),
                ]
            )
    yield "fuse-box", "Nine-way fuse box", "Caja de nueve fusibles", {"black plastic": base, "steel": merge(*hardware)}
    cover = plate(rect(-17, 17, -47, 47, 3), 17, 32, 2) - plate(rect(-15, 15, -45, 45, 2), 16, 30)
    yield "fuse-box-cover", "Fuse box lid", "Tapa de fusiblera", {"clear plastic": cover}
    for i in range(9):
        y = (i - 4) * 10
        ceramic = turned([(0, -12.4), (1.7, -12.4), (3, -9), (3, 9), (1.7, 12.4), (0, 12.4)], 12)
        yield (
            f"fuse-{i + 1}",
            "Torpedo fuse",
            "Fusible torpedo",
            {
                "red plastic" if i < 5 else "white print": at(ceramic, (0, y, 23), (1, 0, 0)),
                "steel": box(-10, 10, y - 1, y + 1, 25.8, 26.4),
            },
        )


def parts():
    yield Part(
        "crankshaft-pulley-single",
        BASIC,
        "Single-groove crankshaft pulley",
        "Polea de cigüeñal de un canal",
        pulley,
        "steel",
        group="accessories",
        place=ENGINE,
        id="crankshaft-pulley",
        source="Catalogue 260, measured hub and 10 mm fan belt. Web estimated.",
    )
    for versions, rating in ((BASIC, 45), (tuple(v for v in VERSIONS if v not in BASIC), 55)):
        yield Part(
            f"battery-{rating}",
            versions,
            f"12 V {rating} Ah battery",
            f"Batería de 12 V {rating} Ah",
            battery,
            group="accessories",
            id="battery",
            source="Owner manual 103, measured tray and posts. Common case estimated.",
        )
    yield Part(
        "battery-top-clamp",
        EARLY,
        "Battery hold-down",
        "Traba superior de batería",
        hold_down,
        BLACK,
        group="accessories",
        source="Catalogue 35–37, 198. Rods estimated.",
    )
    yield Part(
        "battery-foot-clamp",
        VERSIONS[4:],
        "Battery foot clamp",
        "Traba inferior de batería",
        merge(box(-333, -311, 590, 594, 1524, 1590, 1), at(hexagon(13, -18, 8), (-316, 594, 1557), UP)),
        BLACK,
        group="accessories",
        source="Catalogue 198. Lower wedge and screw estimated.",
    )
    yield Part(
        "washer-tank-74",
        EARLY,
        "Windscreen washer bottle",
        "Depósito de lavaparabrisas",
        washer,
        group="systems",
        id="washer-tank",
        source="74BR-17618-A, catalogue 54. Shape estimated from bay-gxl-1974-overhead and bay-gt-1975-front.",
    )
    yield Part(
        "radiator-drain-hose",
        BEFORE_83,
        "Radiator overflow tube",
        "Manguera de rebalse del radiador",
        overflow(),
        "black rubber",
        group="systems",
        id="coolant-overflow-tank",
        source="Catalogue 168, measured neck and estimated open end from bay-1980-canister-distributor.",
    )
    for versions, early in ((EARLY, True), (BEFORE_83[4:], False)):
        yield Part(
            "radiator-cap-" + ("74" if early else "81"),
            versions,
            "Radiator pressure cap",
            "Tapa de radiador",
            pressure_cap(early),
            group="systems",
            place=Frame((86.5, 797, 1737), z=UP),
            id="radiator-cap",
            source="Catalogue 168, measured neck. Top estimated from bay-sp-early-chrome-headers.",
        )
    a = np.radians(3.7)
    lean = Frame((0, 750, 1716), x=(1, 0, 0), z=(0, np.sin(a), np.cos(a))).moved(0, -750, -1716)
    for versions, sport in (((SP79,), True), ((L74, GXL, GT75), False)):
        yield Part(
            "fan-shroud-" + ("sp" if sport else "74"),
            versions,
            "Fan shroud",
            "Encauzador del ventilador",
            shroud(sport),
            "black plastic",
            group="systems",
            id="fan-shroud",
            place=lean,
            source="Catalogue 167–168, measured radiator and fan. Depth estimated from bay-gt-1975-front and bay-sp-early-chrome-headers.",
        )
    yield Part(
        "radiator-support-plate",
        VERSIONS,
        "Vehicle identification plate",
        "Placa de identificación",
        data_plate,
        group="structure",
        place=Frame((-490, 761.4, 1772), x=(1, 0.022, -0.12), z=(-0.022, 1, 0.1)),
        source="Blank plate from id-plate-radiator-support. Estimated size on measured crossmember.",
    )
    for key, en, es, shape in fuses():
        yield Part(
            key + "-74",
            BEFORE_83,
            en,
            es,
            shape,
            group="accessories",
            id="fuse-box",
            place=Frame((542, 781, 905), z=UP),
            source="Catalogue 198–199, nine links inferred from quantities. Pitch and order estimated.",
        )
