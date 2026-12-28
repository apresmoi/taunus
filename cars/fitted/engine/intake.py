"""Argentine air cleaners and carburettors. All coordinates and pivot points in car mm.

[m] accessories/measurements.py FILTER, CARB and BREATHER. Unless marked [m],
dimensions in each section are estimates [e] from the references given there.
"""

from kit import (
    EARLY,
    GHIA,
    GHIAS,
    GT75,
    GT81,
    GXL,
    L74,
    L81,
    MEASURED,
    SP5,
    SP81,
    Frame,
    Mesh,
    Part,
    as_solid,
    at,
    ball,
    box,
    cylinder,
    hexagon,
    hull,
    join,
    loft,
    merge,
    np,
    outline,
    plate,
    rect,
    rod,
    slot,
    smooth,
    tube,
    turned,
    unit,
)

BLACK, RUBBER, CAST, BLUE = "black painted steel", "black rubber", "brushed aluminium", "blue enamel"
UP = (0, 1, 0)
SINGLE = (L74, L81)
TWIN = (GXL, GT75, GHIA, GT81)
CROSS = (L81, GHIA, GT81)
BATH = (
    "Ford 277–278, 80BR-9600-A. bay-gt-1975-front and bay-2300-1979-canister-overhead. Estimated from radiator and servo."
)
DRY = "Ford 277–278, 81BR-9600 A/B. Measured lid and rim. Snorkel and lettering estimated from bay-2300-late-ac-steering."
GAL = "Ford 264–266, manual 135–141, carb-spacer-taunus. Estimated around measured manifold and fuel connection."
EIES = "Ford 268–270, manual 128–134, carb-solex-34 and carb-solex-36-linkage. Measured 34 mm bores and shaft positions."


def item(node, suffix, versions, name, es, shape, material=BLACK, source=BATH):
    # Diagnostic ids in accessories/accessories.json group the removable pieces.
    diagnosis = {
        "breather-hose": "crankcase-breather",
        "carburettor-cover": "carburettor-cover",
        "carburettor-accelerator-pump": "accelerator-pump",
        "carburettor-power-valve": "power-valve",
        "carburettor-base-gasket": "inlet-manifold",
        "throttle-linkage": "throttle-cable",
        "automatic-choke": "automatic-choke",
    }.get(node, "air-filter" if node.startswith("air-filter-") else "carburettor")
    return Part(node + "-" + suffix, versions, name, es, shape, material, source=source, id=diagnosis, group="accessories")


def vertical(shape, x=0, z=0):
    return at(shape, (x, 0, z), UP)


def post(x, z, r, low, high, sides=28):
    return vertical(cylinder(r, low, high, sides), x, z)


def flat(section, low, high, edge=0):
    return vertical(plate(outline(np.asarray(section) * (1, -1)), low, high, edge, edge))


def socket(single, grow, low, high):
    # [m] Solex horn is an oblong with 42 mm centres. [e] Galileo circular seat.
    if single:
        return post(195, 1268, 22 + grow, low, high, 40)
    return hull(*(post(x, 1268, 19 + grow, low, high) for x in (174, 216)))


def clamp(a, direction, radius):
    f = Frame(a, z=direction, y=UP)
    return f.put(
        merge(
            turned([(radius, -6), (radius + 1.4, -6), (radius + 1.4, 6), (radius, 6)], 36),
            box(-10, 10, radius, radius + 7, -5, 5, 2),
            rod((-14, radius + 4, 0), (13, radius + 4, 0), 3, 8),
            rod((12, radius + 4, 0), (18, radius + 4, 0), 4, 6),
        )
    )


def remote():
    # [c 277] [p bay-gxl-1974-overhead, bay-1980-canister-distributor].
    # The rail falls towards the bumper [m] structure/front-rail-left.
    x, z = 351, 1520
    feet = []
    for zz, y in [(1468, 554), (1572, 521)]:
        web = 391 if zz < z else 361
        feet.extend(
            [
                box(361, 397, y, y + 4, zz - 17, zz + 17, 1),
                box(web, web + 4, y + 3, 617, zz - 14, zz + 14, 1),
                box(331, 395, 615, 620, zz - 16, zz + 16, 1),
                vertical(hexagon(13, y + 4, y + 11), 375, zz),
            ]
        )
    yield item(
        "air-filter-bracket",
        "bath",
        EARLY,
        "Oil bath support",
        "Soporte del filtro en baño de aceite",
        merge(*feet, vertical(turned([(66, 610), (73, 610), (77, 615), (97, 615), (97, 620), (66, 620)], 48), x, z)),
    )
    cup = [
        (0, 620),
        (87, 620),
        (96, 623),
        (100, 630),
        (100, 652),
        (104, 655),
        (104, 661),
        (101, 662),
        (101, 667),
        (99, 667),
        (98, 632),
        (94, 626),
        (87, 623),
        (0, 623),
    ]
    yield item(
        "air-filter-housing", "bath", EARLY, "Oil bath sump", "Cuba del filtro de aire", vertical(turned(cup, 56), x, z)
    )
    yield item(
        "air-filter-element",
        "bath",
        EARLY,
        "Oil wetted mesh",
        "Malla filtrante",
        vertical(turned([(42, 634), (87, 634), (91, 638), (91, 698), (86, 702), (42, 702)], 48), x, z),
        "steel",
    )
    start = np.array([x, 731, z])
    d = unit(np.array([-96, 51, -54]))
    end = start + d * 144
    lid = vertical(
        turned(
            [
                (0, 756),
                (66, 755),
                (88, 751),
                (97, 745),
                (101, 736),
                (101, 663),
                (106, 663),
                (106, 668),
                (103, 668),
                (103, 734),
                (101, 742),
                (95, 749),
                (87, 754),
                (64, 758),
                (0, 759),
            ],
            56,
        ),
        x,
        z,
    )
    neck = rod(start, end, 35.5, 40) + ball(start, 36, 32)
    yield item(
        "air-filter-lid",
        "bath",
        EARLY,
        "Cleaner hood and outlet",
        "Tapa y salida del filtro",
        (lid + neck + rod((264, 741, 1525), (240, 741, 1525), 9))
        - rod(start, end + d, 33, 32)
        - post(x, z, 39, 700, 754)
        - rod((269, 741, 1525), (238, 741, 1525), 7),
    )
    clips = []
    for angle in np.radians([0, 120, 240]):
        f = Frame((x, 0, z), z=(np.cos(angle), 0, np.sin(angle)), y=UP)
        clips += [
            f.put(box(-10, 10, 636, 649, 99, 106, 2)),
            f.put(rod((-12, 645, 106), (12, 645, 106), 3)),
            f.put(
                tube([(-8, 645, 106), (-8, 660, 113), (-7, 671, 105), (7, 671, 105), (8, 660, 113), (8, 645, 106)], 1.8, 8)
            ),
        ]
    yield item("air-filter-clips", "bath", EARLY, "Spring catches", "Broches del filtro", merge(*clips), "steel")
    # [p bay-sp-early-chrome-headers] Cuffs fit over the two spigots.
    path = smooth(
        [end - 18 * d, end, end + 14 * d, (207, 811, 1417), (198, 824, 1373), (195, 821, 1344), (195, 821, 1326)], 2.4
    )
    # Keep the band seats straight for the full width of the two clamps.
    path[:9] = end + np.linspace(-18, 1, 9)[:, None] * d
    path[-9:] = np.c_[np.full(9, 195), np.full(9, 821), np.linspace(1345, 1326, 9)]
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    ribs = np.minimum(distance, distance[-1] - distance)
    radii = 39 + 5 * np.where(ribs > 22, 0.5 - 0.5 * np.cos((distance - 20) * 2 * np.pi / 10), 0)
    yield item(
        "air-filter-hose",
        "bath",
        EARLY,
        "Corrugated intake hose",
        "Manguera corrugada de admisión",
        duct(path, radii, 36.6),
        RUBBER,
    )
    for label, p, v in [("filter", end - 9 * d, d), ("elbow", (195, 821, 1335), (0, 0, 1))]:
        yield item(
            "air-filter-hose-clamp", label, EARLY, "Intake hose clamp", "Abrazadera de admisión", clamp(p, v, 39.3), "steel"
        )
    for single, versions in [(True, (L74,)), (False, EARLY[1:])]:
        # [c 278] 74BR-9632-A/B [p bay-l-1980-2000-elbow].
        def hood(g, single=single):
            return hull(socket(single, 5 + g, 777, 789), rod((195, 821, 1268), (195, 821, 1323 + g), 35.5 + g, 36))

        elbow = join(hood(0), socket(single, 9, 770, 786)) - hood(-3) - socket(single, 4, 769, 789)
        elbow += rod((195, 821, 1322), (195, 821, 1345), 35.5, 36)
        elbow -= rod((195, 821, 1318), (195, 821, 1347), 33, 36)
        yield item(
            "air-filter-elbow",
            "single" if single else "twin",
            versions,
            "Carburettor intake elbow",
            "Codo de entrada al carburador",
            elbow,
        )


def duct(path, radii, bore, sides=20):
    # Carry both walls around the bend and close only the annulus at either end.
    rings = []
    for r in (radii, bore):
        m = tube(path, np.broadcast_to(r, len(path)), sides)
        rings.append(m.points.reshape(-1, sides, 3))
    return loft(np.vstack([rings[0], rings[1][::-1]]), closed_path=True)


# [m] Inclination of the measured cleaner, including the side slope over the cam cover.
LID = Frame((140.8, 849.4, 1316.2), z=(0.0629, 0.9969, 0.0472))


def dry():
    # [m] The two lower pressings share the SP rim, but the duct goes across the engine.
    bowl = turned(
        [
            (0, -60),
            (147, -60),
            (153, -59),
            (158.5, -57.4),
            (163, -54.6),
            (166, -50.8),
            (167.5, -47.5),
            (174.3, -45.5),
            (176.8, -43),
            (176.8, -21),
            (175.3, -21),
            (175.3, -42.3),
            (173.6, -44),
            (166.4, -46),
            (164.6, -50.2),
            (161.9, -53.6),
            (157.9, -56),
            (152.6, -57.5),
            (146.8, -58.5),
            (0, -58.5),
        ],
        72,
    )
    # [p bay-gt-1981-retrofit] Pressed halves with a pinch seam and three stiffening beads.
    stations = [(150, 0, 62, 14), (184, -4, 61, 15), (297, -22, 57, 16), (354, -35, 46, 16), (371, -40, 43, 17)]

    def shell(g):
        rows = []
        for x, y, w, h in stations:
            yz = rect(-w - g, w + g, -h - g, h + g, 8, 4).to_polygons()[0]
            rows.append([(-x, y + a, b - 34) for a, b in yz])
        return as_solid(loft(rows))

    outer = shell(0)
    seam = as_solid(
        loft([[(-x, y + a * (w + 4), b - 34) for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]] for x, y, w, h in stations])
    )
    ribs = [rod((-x, y - w, -19), (-x, y + w, -19), 3, 12) for x, y, w in [(211, -8, 50), (257, -15, 48), (303, -23, 45)]]
    inner = shell(-2)
    # Extend the cutting tool through the lip without thinning either side.
    duct_shell = (outer + seam) - cylinder(166, -80, 0)
    base = LID.put(join(bowl, duct_shell, *ribs) - inner - inner.translate((-4, 0, 0)))
    stub = [(98.6, 769.5, 1457.1), (94.1, 774.7, 1450.8), (91.2, 780.5, 1447), (90, 791, 1445.6)]
    base = (base + as_solid(tube(stub, 9, 16))) - as_solid(tube(stub, 7, 16))
    for single, versions in [(True, (L81,)), (False, (GHIA, GT81))]:
        well = socket(single, 11, 764.5, 810) - socket(single, 9.5, 766, 812) - socket(single, 4.5, 763, 768)
        well -= LID.put(cylinder(130, -58.55, 10))
        yield item(
            "air-filter-housing",
            "cross-single" if single else "cross-twin",
            versions,
            "Air cleaner with transverse inlet",
            "Carcasa de filtro de aire con toma transversal",
            (base - socket(single, 9.5, 770, 820)) + well,
            BLUE,
            DRY,
        )
    # [p bay-2300-late-ac-steering] Rounded triangular transfer, read from the grille.
    for label, versions in [("0", (L81,)), ("3", (GHIA, GT81, GHIAS, SP81, SP5))]:
        backing = plate(outline([(-65, -45), (65, -45), (0, 81)], 14), -4, 6.1)
        backing -= turned([(0, -6), (90, -6), (90, -2.5), (70, 0), (50, 3.6), (0, 5)], 48)
        ink = [box(-33, 33, -21, -17, 6.1, 6.8), box(-3, 3, -11, -6, 6.1, 6.8)]
        for offset, digit in [(-19, "2"), (19, label)]:
            for code, (a, b, c, d) in enumerate(
                [
                    (-12, 12, 9, 14),
                    (-12, 12, -1, 4),
                    (-12, 12, -11, -6),
                    (-12, -7, 2, 11),
                    (7, 12, 2, 11),
                    (-12, -7, -9, 1),
                    (7, 12, -9, 1),
                ]
            ):
                if code in {"2": [3, 6], "3": [3, 5], "0": [1]}[digit]:
                    continue
                ink.append(box(offset + a, offset + b, c, d, 6.1, 6.9))
        yield item(
            "air-filter-label",
            "2" + label,
            versions,
            "2." + label + " air cleaner decal",
            "Calcomanía 2." + label + " del filtro de aire",
            {"white print": LID.put(backing), BLACK: LID.put(join(*ink))},
            source=DRY,
        )


def breathers():
    # [c 279] [p bay-l-1980-2000-elbow]. The measured separator, valve and
    # both PCV lines already terminate on the common manifold. Restore the cap line.
    for kind, versions, path in [
        (
            "bath",
            EARLY,
            [
                (248, 741, 1525),
                (213, 752, 1513),
                (143, 784, 1465),
                (117, 802, 1382),
                (110, 808, 1338),
                (89, 805, 1194),
                (71, 798, 1135),
                (43, 800, 1126),
            ],
        ),
        (
            "cross",
            CROSS + (GHIAS, SP81, SP5),
            [
                (98.6, 769.5, 1457.1),
                (114, 759, 1469),
                (143, 752, 1471),
                (103, 737, 1412),
                (96, 731, 1334),
                (93, 750, 1214),
                (75, 780, 1150),
                (43, 800, 1126),
            ],
        ),
    ]:
        yield item(
            "breather-hose",
            kind,
            versions,
            "Air cleaner to oil cap hose",
            "Manguera de respiradero a tapa de aceite",
            duct(smooth(path, 17), 10, 7, 12),
            RUBBER,
            "Ford 279, bay-l-1980-2000-elbow. Estimated route to measured filler cap.",
        )


def galileo():
    # [p carb-spacer-taunus, c 264] [m] Manifold pad y=672. The underside
    # opens into both holes of the common plenum. The upper face has a single bore.
    def part(node, name, es, shape, material=CAST):
        return item(node, "galileo", SINGLE, name, es, shape, material, GAL)

    def bore(r=17):
        return post(195, 1268, r, 665, 790, 36)

    stays = [(x, z) for x in (145.6, 244.4) for z in (1250, 1286)]
    base = hull(*(post(x, z, 10, 672, 684, 16) for x, z in stays), post(195, 1268, 36, 672, 684))
    underside = hull(post(174, 1268, 18, 671, 674), post(216, 1268, 18, 671, 674), post(195, 1268, 17, 681, 684))
    base = base - underside - bore()
    nuts = []
    for x, z in stays:
        base -= post(x, z, 4.5, 671, 685, 12)
        nuts.extend([post(x, z, 8, 684, 685, 16), vertical(hexagon(12, 685, 691), x, z), post(x, z, 4, 672, 694, 12)])
    yield part(
        "carburettor-base-gasket",
        "Single throat adaptor",
        "Adaptador de una boca",
        {CAST: base, "steel": merge(*nuts), "brass": rod((234, 681, 1282), (261, 683, 1286), 3)},
    )
    bore_bolts = [(164, 1268), (226, 1268)]
    flange = vertical(plate(slot((-31, 0), (31, 0), 10), 684, 691, 1, 1), 195, 1268) + post(195, 1268, 27, 684, 692.7)
    base = join(flange, post(195, 1268, 23, 690, 711), rod((195, 700, 1236), (195, 700, 1298), 8))
    for x, z in bore_bolts:
        base -= post(x, z, 4, 683, 693)
    yield part(
        "carburettor-throttle-body",
        "Throttle housing",
        "Base del carburador",
        {
            CAST: base - bore() - rod((195, 700, 1230), (195, 700, 1302), 4.2),
            "steel": merge(*(vertical(hexagon(12, 691, 698), x, z) for x, z in bore_bolts)),
        },
    )
    # [c 264] Spring-loaded mixture needle, on the outboard face.
    spring = np.linspace(0, 9 * np.pi, 56)
    yield part(
        "carburettor-idle-screws",
        "Idle mixture screw",
        "Tornillo de mezcla de ralentí",
        {
            "brass": merge(rod((216, 702, 1279), (239, 702, 1279), 2), at(hexagon(8, 0, 4), (236, 702, 1279), (1, 0, 0))),
            "steel": tube(
                np.c_[np.linspace(218, 236, len(spring)), 702 + 3 * np.cos(spring), 1279 + 3 * np.sin(spring)], 0.65, 6
            ),
        },
    )

    # [manual figs 117–120] Cast float chamber and bridge to the main well.
    def bowl(g, low, high, edge):
        return flat([(159 + g, 1293 + g), (231 - g, 1293 + g), (225 - g, 1359 - g), (165 + g, 1359 - g)], low, high, edge)

    def deck(low, high):
        return hull(bowl(-2, low, high, 0), post(195, 1268, 29, low, high))

    def cavity(low, high):
        return bowl(5, low, high, 2)

    ribs = [rod((x, 711, 1358), (x, 743, 1358), 1.7, 10) for x in (173, 195, 217)]
    body = join(
        bowl(0, 706, 746, 4),
        post(195, 1268, 24, 711, 746),
        deck(740, 746),
        box(182, 208, 713, 741, 1283, 1300, 3),
        rod((151, 726, 1320), (169, 726, 1320), 9),
        *ribs,
    )
    yield part(
        "carburettor-body",
        "Main casting and float bowl",
        "Cuerpo con cuba",
        body
        - cavity(711, 750)
        - bore()
        - post(195, 1335, 4, 705, 715)
        - post(151, 1320, 10.1, 704, 744)
        - post(195, 1290, 4.1, 718, 747),
    )
    yield part(
        "carburettor-cover-gasket",
        "Bowl gasket",
        "Junta de tapa de cuba",
        deck(746, 747.5) - cavity(742, 752) - bore(19),
        RUBBER,
    )
    screws = []
    for x, z in [(168, 1356), (222, 1356), (168, 1291), (222, 1291), (195, 1245)]:
        screws.append(post(x, z, 4, 755, 759, 16) - box(x - 5, x + 5, 757, 760, z - 0.7, z + 0.7))
    horn = vertical(
        turned([(0, 754), (26, 754), (25, 758), (22, 762), (22, 779), (23, 779), (23, 782), (0, 782)]), 195, 1268
    )
    cover = join(
        deck(747.5, 755),
        horn,
        bowl(9, 753, 760, 3),
        box(181, 216, 748, 761, 1342, 1380, 3),
        box(189, 203, 748, 757, 1350, 1375, 2),
        rod((196, 754, 1372), (234, 754, 1372), 7),
    )
    inlet = rod((233, 754, 1372), (256, 754, 1372), 4.5)
    fuel = (
        rod((196, 754, 1372), (257, 754, 1372), 3)
        + rod((196, 754, 1372), (196, 754, 1347), 3)
        + post(196, 1347, 3, 746, 755)
    )
    yield part(
        "carburettor-cover",
        "Air horn and bowl lid",
        "Tapa de cuba y boca de aire",
        {
            CAST: cover - bore() - post(195, 1268, 20, 755, 785) - fuel - rod((160, 766, 1268), (225, 766, 1268), 2.8),
            "steel": merge(*screws),
            "brass": inlet - fuel,
        },
    )
    yield part(
        "carburettor-float",
        "Hinged float and needle",
        "Flotante y punzúa",
        merge(
            bowl(11, 719, 736, 6),
            rod((171, 740, 1305), (219, 740, 1305), 2),
            box(190, 200, 733, 741, 1303, 1348, 1),
            post(196, 1347, 2, 735, 749),
        ),
        "brass",
    )
    # [manual 139,399] Vacuum-operated enrichment valve and plug below the bowl.
    valve = vertical(
        turned([(2, 689), (7, 689), (7, 696), (12, 698), (13, 702), (13, 705), (6, 706), (4, 715), (2, 715)]), 195, 1335
    )
    yield part(
        "carburettor-power-valve",
        "Power valve",
        "Válvula de potencia",
        {CAST: valve, "brass": vertical(hexagon(14, 685, 689), 195, 1335)},
    )
    pump = vertical(
        turned([(0, 705), (7, 705), (10, 709), (10, 737), (12, 737), (12, 741), (9, 744), (3, 744), (3, 750), (0, 750)]),
        151,
        1320,
    )
    yield part(
        "carburettor-accelerator-pump",
        "Plunger pump and rocker",
        "Bomba de pique y balancín",
        {
            CAST: pump,
            "steel": merge(
                rod((151, 748, 1320), (143, 725, 1291), 3),
                rod((143, 725, 1291), (175, 704, 1226), 1.6),
                ball((143, 725, 1291), 4),
            ),
        },
    )


# [m] throttle cable ball (196,692,1195). Rotate each throttle about +Z
# through (x,y,1268) below. Choke plates rotate about +X at y=766,z=1268.
THROTTLES = {"galileo": (195, 700), "primary": (216, 690), "secondary": (174, 690)}


def metering():
    for key, (x, y) in THROTTLES.items():
        single = key == "galileo"
        versions, source = (SINGLE, GAL) if single else (TWIN, EIES)

        def part(node, name, es, shape, material=CAST, key=key, versions=versions, source=source):
            return item(node, key, versions, name, es, shape, material, source)

        # [manual figs 111 and 119] Waist and booster sizes [e].
        throat = {"primary": 11.5, "secondary": 13, "galileo": 12}[key]
        vent = vertical(
            turned(
                [
                    (16.7, 713),
                    (16.95, 714),
                    (16.95, 744),
                    (16, 745),
                    (throat + 1, 741),
                    (throat, 737),
                    (throat, 733),
                    (16, 713),
                ],
                32,
            ),
            x,
            1268,
        )
        booster = vertical(turned([(4, 733), (5, 742), (5, 745), (4, 745), (2.8, 742), (3.6, 733)], 20), x, 1268)
        yield part(
            "carburettor-venturi",
            "Venturi and auxiliary diffuser",
            "Difusor y centrador",
            merge(vent, booster, rod((x, 742, 1272), (x, 742, 1285), 1.8)),
        )
        jet = vertical(
            turned([(1, 719), (3, 719), (3, 738), (4, 739), (4, 744), (1, 744)], 16), x, 1290 if single else 1307
        )
        if not single:
            # The removable jet carrier registers against the forward wall of the casting.
            carrier = post(x, 1307, 5, 706, 738, 16) - post(x, 1307, 3.1, 718, 739, 16)
            yield part("carburettor-jet-holder", "Jet well", "Portasurtidor", carrier)
        yield part(
            "carburettor-jet",
            "Slotted air corrector",
            "Surtidor de aire",
            jet - box(x - 5, x + 5, 742, 746, 1289.4 if single else 1306.4, 1290.6 if single else 1307.6),
            "brass",
        )
        centre = (x, y, 1268)
        disc = at(cylinder(16.75, -0.65, 0.65, 40), centre, (0.122, 0.9925, 0))
        shaft = rod((x, y, 1214 if key == "secondary" else 1198), (x, y, 1297), 3.9 if single else 4.4)
        screws = [post(x, z, 2.4, y + 3.4, y + 5, 12) for z in (1261, 1275)]
        yield part(
            "throttle-valves",
            "Throttle butterfly and spindle",
            "Mariposa y eje de aceleración",
            {"brass": disc - shaft, "steel": merge(shaft, *screws)},
        )
        # [p carb-solex-34] The Solex has a split oblong horn.
        blade = cylinder(18.8, -0.65, 0.65, 32) if single else plate(rect(-17, 17, -15, 15, 11), -0.65, 0.65)
        yield part(
            "choke-plate",
            "Choke butterfly",
            "Mariposa del cebador",
            at(blade, (x, 766, 1268), z=(0, 0.309, -0.951), x=(1, 0, 0))
            - rod((x - 22, 766, 1268), (x + 22, 766, 1268), 2.62),
            "brass",
        )


def controls():
    for single, versions in [(True, SINGLE), (False, TWIN)]:
        tag = "galileo" if single else "progressive"
        x, y = THROTTLES["galileo" if single else "primary"]
        # [c 268] Lost motion in the slotted link delays the second throttle.
        lever = plate(slot((x, y), (196, 692), 7), 1207, 1210)
        links = [
            lever,
            rod((196, 692, 1195), (196, 692, 1211), 3),
            ball((196, 692, 1195), 4),
            at(hexagon(12, 0, 6), (x, y, 1200)),
        ]
        if not single:
            links += [
                plate(slot((216, 690), (210, 711), 6), 1222, 1225),
                plate(slot((174, 690), (179, 711), 6), 1218, 1221),
                plate(slot((179, 711), (210, 711), 6) - slot((178, 711), (192, 711), 3), 1225.6, 1228.6),
                rod((179, 711, 1217), (179, 711, 1230), 2.7),
                rod((210, 711, 1221), (210, 711, 1230), 3),
                at(hexagon(11, 0, 5), (174, 690, 1213)),
            ]
        else:
            links.extend([plate(slot((195, 700), (175, 704), 5), 1224, 1227), rod((195, 700, 1223), (195, 700, 1237), 5)])
        a = np.linspace(0, 10 * np.pi, 76)
        links.append(tube(np.c_[x + 6 * np.cos(a), y + 6 * np.sin(a), np.linspace(1226, 1231, len(a))], 0.75, 6))
        yield item(
            "throttle-linkage",
            tag,
            versions,
            "Throttle lever and return spring",
            "Palanca y resorte de aceleración",
            merge(*links),
            "steel",
            GAL if single else EIES,
        )
        yield item(
            "choke-spindle",
            tag,
            versions,
            "Choke spindle",
            "Eje del cebador",
            rod((159 if single else 146, 766, 1268), (220 if single else 240, 766, 1268), 2.6),
            "steel",
            GAL if single else EIES,
        )
    # [manual 129–130,141] Manual choke. Bulkhead entry [e].
    for versions, x in [(SINGLE, 159), ((GXL, GT75), 146)]:
        path = smooth([(x, 749, 1227), (x, 748, 1176), (169, 749, 1060), (249, 745, 951), (299, 727, 887)], 12)
        lever = at(plate(slot((0, 0), (-17, 12), 4), -2, 2), (x, 766, 1268), z=(1, 0, 0), x=UP)
        yield item(
            "choke-cable",
            "single" if versions == SINGLE else "twin",
            versions,
            "Manual choke cable and lever",
            "Cable y palanca de cebador",
            {
                RUBBER: tube(path, 3, 10),
                "steel": merge(lever, rod(path[0], (x, 749, 1280), 1.2), rod((x, 749, 1223), (x, 749, 1238), 4)),
            },
            source=GAL if versions == SINGLE else EIES,
        )
    yield item(
        "automatic-choke", "progressive", (GHIA, GT81), "Water heated choke", "Cebador automático", water_choke, CAST, EIES
    )


def water_choke():
    # [m] Retain the exact coolant connections and housing, excluding the
    # blades and through shaft which now have independent animation pivots.
    import trimesh

    scene = trimesh.load_scene(MEASURED.parent / "accessories/accessories.glb")
    transform, key = scene.graph["automatic-choke"]
    mesh = scene.geometry[key].copy().apply_transform(transform)
    mesh.merge_vertices()
    return merge(*(Mesh(c.vertices * 1000, c.faces) for c in mesh.split(only_watertight=False) if c.bounds[0, 2] < 1.25))


def parts():
    yield from remote()
    yield from dry()
    yield from breathers()
    yield from galileo()
    yield from metering()
    yield from controls()
