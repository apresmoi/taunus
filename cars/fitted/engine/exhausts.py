"""Ford exhausts and one-dimensional flow paths. Run with cars/fitted on PYTHONPATH to refresh exhausts.json."""

import runpy
from types import SimpleNamespace

from kit import *

# Load by path because the interior, systems and accessories all call their dimensions measurements.
A = SimpleNamespace(**runpy.run_path(str(MEASURED.parent / "accessories/measurements.py")))
S = SimpleNamespace(**runpy.run_path(str(MEASURED.parent / "systems/measurements.py")))
SP = (SP79, GHIAS, SP81, SP5)
STANDARD = (L74, GXL, GT75, L81, GHIA, GT81)
F = A.PORT_FLANGE
FACE = -A.HEAD_HALF - F["gasket"] - 0.05
OUT = (-1, 0, 0)
FORWARD = (0, 0, 1)
OUT_STEP = -9 * A.AXES[0]
PORTS = [(FACE, A.PORT_Y, z) for z in A.PORT_Z]
# [p exhaust-cast-taunus] Two swept branches, a diagonal web and ribs. Depth and drop [e].
OUTLET = (-174, 128, -108)
JUNCTION = (-174, 171, -99)
BRANCHES = [
    [(-109, 257, 186), (-132, 253, 162), (-148, 229, 112), (-172, 214, 50), (-174, 190, -49), JUNCTION],
    [(-119, 262, 90), (-137, 244, 76), (-139, 228, 35), (-142, 224, -12), (-155, 207, -67), JUNCTION],
    [(-119, 262, -16), (-134, 246, -26), (-142, 224, -12)],
    [(-120, 262, -124), (-147, 248, -120), (-165, 219, -110), JUNCTION],
]


def curve_path(points):
    return thinned(smooth(points, 5), 6, 65)


def paths(sport):
    """Adjacent pieces share endpoints. Bores and hidden junctions are estimates in mm."""
    ways = {}

    def add(key, diameter, points):
        ways[key] = (diameter, np.asarray(points, float))

    if sport:
        # [p engine-sp-1979-headers, bay-sp-early-chrome-headers] 1 passes under 2 and 3.
        # Pair opposite strokes [e]. The measured 4 into 1 has different crossings.
        pairs = [(-192, 454, 1180), (-252, 454, 1180)]
        primary = [
            [(-122, 640, 1462), (-165, 595, 1405), (-182, 555, 1300), (-192, 508, 1245)],
            [(-169, 638, 1385), (-246, 622, 1350), (-266, 564, 1288), (-260, 508, 1245)],
            [(-160, 634, 1265), (-239, 615, 1240), (-250, 560, 1205), (-244, 508, 1199)],
            [(-137, 627, 1160), (-175, 604, 1152), (-189, 552, 1171), (-192, 508, 1199)],
        ]
        for i, (port, bends) in enumerate(zip(PORTS, primary)):
            start = A.to_car([port, np.add(port, (-23, 0, 0))])
            add(f"port{i + 1}", 35, curve_path([*start, *bends, pairs[i in (1, 2)]]))
        end = (-193, 235, 886)
        for pair, (x, y, z) in zip(("14", "23"), pairs):
            add(
                "pair" + pair,
                42,
                curve_path(
                    [(x, y, z), (x - 8, 414, 1130), (x - 52, 369, 1060), (x - 39, 320, 1002), (x - 12, 273, 938), end]
                ),
            )
        start = [end]
    else:
        for i, (port, branch) in enumerate(zip(PORTS, BRANCHES)):
            if i == 1:
                add("pair23", 40, A.to_car(curve_path(branch[3:])))
                branch = branch[:4]
            add(f"port{i + 1}", 35, A.to_car(curve_path([port, *branch])))
        add("outlet", 45, A.to_car([JUNCTION, OUTLET]))
        start = [A.to_car([OUTLET])[0], (-189, 448, 1150), (-251, 374, 1068), (-235, 300, 980), (-186, 237, 898)]
    # [m] Gearbox crossing, middle hanger and axle. [c 172] Longer front box, offset rear.
    # [e] Same replacement front silencer 78BR-5K214-A for all bodies [c 173].
    add(
        "front",
        47,
        curve_path(
            [
                *start,
                (-176, 202, 831),
                (-181.5, 180.5, 690),
                (-161, 174, 613),
                (90, 184, 397),
                (140, 191, 330),
                (145, 191, 285),
            ]
        ),
    )
    add("frontBox", 47, [(145, 191, 285), (77, 178, -190)])
    add(
        "middle",
        47,
        curve_path([(77, 178, -190), (70, 183, -400), (78, 184, -648), (96, 188, -865), (157, 206, -958), S.JOINT["at"]]),
    )
    add(
        "arch",
        47,
        curve_path(
            [
                *S.REAR_PIPE[:1],
                (333, 290, -1170),
                (316, 428, -1184),
                (286, 465, -1230),
                (250, 468, -1335),
                (237, 419, -1383),
                (260, 335, -1440),
                (405, 304, -1538),
                (552, 302, -1650),
            ]
        ),
    )
    add("rearBox", 49 if sport else 44, [(552, 302, -1650), (605, 350, -2020)])
    bend = curve_path(
        [(605, 350, -2020), (603, 349, -2038), (594, 343, -2061), (542, 334, -2102), (531, 335, -2121), (526, 337, -2140)]
    )
    add("tail", 49 if sport else 44, [*bend, (510, 346, -2223)])
    return ways


def flange(centres, holes, low, high):
    """The local z axis points down the pipe. Hole coordinates are those of the studs."""
    return hull(*(cylinder(r, low, high, 20).translate((x, y, 0)) for x, y, r in centres)) - join(
        *(cylinder(r, low - 1, high + 1, 16).translate((x, y, 0)) for x, y, r in holes)
    )


def casting():
    # [e] Blend the sand cores into one casting, with a thicker throat below the junction.
    segments = []
    for port, branch in zip(PORTS, BRANCHES):
        path = np.array([(FACE - 26, port[1], port[2]), *branch])
        for a, b in zip(path, path[1:]):
            segments.append((a, b - a, (19 if a[2] > 120 else 22) if a[0] > -150 else 25))
    segments.append((JUNCTION, np.subtract(OUTLET, JUNCTION), 30))

    def field(p):
        d = 500.0
        for a, v, r in segments:
            q = p - a
            t = np.clip(np.einsum("ij,j->i", q, v) / (v @ v), 0, 1)
            d = soft_min(d, np.linalg.norm(q - t[:, None] * v, axis=1) - r, 10)
        return np.maximum(d, np.maximum(p[:, 0] - FACE + 11, 140 - p[:, 1]))

    body = skin(field, (-220, 115, -170), (-74, 312, 250), 3, 5400, solid=True)
    bits = []
    for port in PORTS:
        bosses = [(x, y, 13) for x, y in F["bolts"]]
        holes = [(x, y, 5.5) for x, y in F["bolts"]]
        foot = flange([(0, 0, 29), *bosses], [(0, 0, 17.5), *holes], 0, 13)
        collar = turned([(17.5, 12), (21, 12), (19.5, 24), (17.5, 24)], 24)
        bits.append(at(merge(foot, collar), port, OUT, FORWARD))
        body -= at(cylinder(17.5, 0, 23, 20), port, OUT)
        for x, y in F["bolts"]:
            body -= at(cylinder(10.5, 10, 31, 16), np.add(port, (0, y, x)), OUT)
    # [p exhaust-cast-taunus] Cored pads, raised foundry roundel and two ribs up the web.
    for z, y in [(103, 229), (-53, 229)]:
        pad = box(-193, -151, y - 12, y + 12, z - 12, z + 12, 2) - rod((-197, y, z), (-179, y, z), 3.6)
        bits.append(pad)
    for offset in (0, 13):
        bits.append(rod((-195, 206 + offset, 57), (-200, 169 + offset, -93), 4.5))
    bits += [
        at(turned([(9, 0), (12, 0), (12, 4), (9, 4)]), (-193, 209, -79), OUT),
        box(-197, -191, 207, 210, -85, -73),
        box(-197, -191, 203, 215, -81, -78),
    ]
    # [e] Heat stove with a rolled lip on its hose connection.
    bits += [
        box(-189, -122, 247, 281, 8, 69, 6),
        at(turned([(17, 0), (20, 0), (20, 20), (21, 22), (20, 24), (17, 24)]), (-155, 280, 39), (0, 1, 0)),
    ]
    body -= at(cylinder(22.5, -40, 10), OUTLET, (0, -1, 0))
    return merge(body, *bits).moved(A.AXES.T, A.ORIGIN)


def silencer(a, b, half):
    # [c 172] Drawn end caps inside rolled seams. [m] Rim section from systems/exhaust.py.
    axis = unit(np.subtract(a, b))
    x = unit(np.cross((0, 1, 0), axis))
    y = np.cross(axis, x)
    theta = np.arange(40) * np.pi / 20
    rim = [(11, -5), (4, -4), (0, -1), (0, 2), (3, 3), (8, 3), (10, 0)]
    rings = []
    for d, g in rim + [(np.linalg.norm(np.subtract(a, b)) - d, g) for d, g in reversed(rim)]:
        rings.append(b + axis * d + np.outer(np.cos(theta) * (half[0] + g), x) + np.outer(np.sin(theta) * (half[1] + g), y))
    return loft(rings)


def box_with_necks(dimensions, ways, inlet, outlet):
    # [c 172] The pressed necks take the pipe ends through the recessed caps.
    bits = [silencer(*dimensions)]
    for key, end, neighbour in [(inlet, -1, -2), (outlet, 0, 1)]:
        bore, path = ways[key]
        r = bore / 2 + 1.6
        axis = unit(path[neighbour] - path[end])
        bits.append(
            at(
                turned([(0, -20), (r + 5, -20), (r + 5, -8), (r + 3, -4), (r + 3, 7), (r + 2, 10), (0, 10)], 24),
                path[end],
                axis,
            )
        )
    return merge(*bits)


FRONT = ((122, 195, 285), (97, 178, -190), (72, 51))
REAR = ((572, 318, -1650), (584, 371, -2020), (71, 51))
REAR_SP = (*REAR[:2], (77, 55))  # [c 173] 78BR-5K244-C. Greater section and bore [e].


def head_bolts():
    # [c 249, 250] Eight head fasteners. Only the exposed lengths are modelled.
    bolt = merge(cylinder(4.9, 0, 13, 12), cylinder(9.5, 13, 15, 16), hexagon(16, 15, 22))
    return merge(*(at(bolt, np.add(p, (0, y, z)), OUT, FORWARD) for p in PORTS for z, y in F["bolts"])).moved(
        A.AXES.T, A.ORIGIN
    )


def coupling(sport):
    # [c 249–250] Cast outlet on two studs, SP twin outlet with three M10 screws.
    if sport:
        origin = (-222, 454, 1180)
        axis = (0, -0.62, -0.78)
        bosses = [(-58, 17), (58, 17), (0, -35)]
        holes = [(x, 0, 21) for x in (-30, 30)]
    else:
        origin = A.to_car([OUTLET])[0]
        axis = -A.AXES[1]
        bosses = [(-46, 0), (46, 0)]
        holes = [(0, 0, 23)]
    centres = [(x, y, r + 9) for x, y, r in holes] + [(x, y, 13) for x, y in bosses]
    holes += [(x, y, 5.5) for x, y in bosses]

    def put(part):
        return at(part, origin, axis, (1, 0, 0))

    layers = [put(flange(centres, holes, a, b)) for a, b in [(-13, 0), (0, 2), (2, 12)]]
    stud = merge(
        cylinder(5, -14, 26, 12, 1),
        cylinder(10, 12, 14, 16),
        hexagon(17, 14, 22),
        *([hexagon(17, -20, -13)] if sport else []),
    )
    bolts = [put(stud.moved(np.eye(3), (x, y, 0))) for x, y in bosses]
    result = {"black painted steel": layers[1], "steel": merge(layers[2], *bolts)}
    if sport:
        result["steel"] = merge(result["steel"], layers[0])
    else:
        result["cast iron"] = layers[0]
    return result


def clamp(at_point, way):
    # [c 172 view B] A folded saddle and a U bolt around the expanded pipe socket.
    arc = np.linspace(0, np.pi, 17)
    u = [(32, -41, 0), *[(32 * np.cos(t), 32 * np.sin(t), 0) for t in arc], (-32, -41, 0)]
    saddle = box(-39, 39, -30, -7, -8, 8, 1) - cylinder(28, -12, 12)
    nuts = [at(hexagon(13, 0, 7), (x, -30, 0), (0, -1, 0)) for x in (-32, 32)]
    return at(
        merge(tube(u, 3.5, 10), saddle, *nuts, turned([(25, -21), (27, -21), (28, -18), (28, 19), (25, 22)], 24)),
        at_point,
        way,
    )


def tail(sport, path):
    # [m] Axis of body/exhaust-tip. The large replacement sleeve is omitted.
    # [e] Swaged chrome finisher on the SP. The open end has a recessed dark bore.
    r = 26.1 if sport else 23.6
    axis = unit(path[-1] - path[-2])
    length = np.linalg.norm(path[-1] - path[-2])
    shell = turned([(r - 1.6, -length), (r, -length), (r, 0), (r - 1.6, 0)])
    shapes = {
        "steel": merge(tube([*path[:-1], path[-2] + axis * 2], r, 20), at(shell, path[-1], axis)),
        "black painted steel": at(cylinder(r - 1.5, -80, -79), path[-1], axis),
    }
    if sport:
        shapes["chromed metal"] = at(
            turned([(26, -81), (28, -81), (31, -66), (31, 0), (30, 2), (27, 2), (26, 0)], 36), path[-1], axis
        )
    return shapes


def parts():
    yield Part(
        "exhaust-manifold-cast",
        STANDARD,
        "Cast exhaust manifold",
        "Múltiple de escape de fundición",
        casting(),
        "cast iron",
        "photo",
        "74BR-9430-A, exhaust-cast-taunus. Port centres measured, depth estimated.",
        [(249, "33")],
        id="exhaust-headers",
        group="accessories",
    )
    yield Part(
        "exhaust-flange-bolts-cast",
        STANDARD,
        "Manifold bolts",
        "Bulones del múltiple",
        head_bolts(),
        "steel",
        source="Measured hole positions, Ford p. 249.",
        catalogue=[(249, "35")],
        id="exhaust-headers",
        group="accessories",
    )
    # [m] The rear rubber remains on the rail. Extend its hook to the shorter Ford can.
    hook = S.REAR_HANGER["hook"]
    yield Part(
        "exhaust-rear-hook",
        VERSIONS,
        "Rear silencer hook",
        "Gancho del silenciador trasero",
        merge(
            tube(curve_path([hook, (590, 426, -2032), (585, 420, -2016), (583, 405, -2013)]), 4, 12),
            box(574, 594, 393, 411, -2017, -2011, 2),
        ),
        "steel",
        source="Ford p. 172, detail C. Hook length estimated.",
        catalogue=[(172, "21")],
        id="exhaust-rear-hanger",
        group="systems",
    )
    for sport, versions, suffix in [(False, STANDARD, "standard"), (True, SP, "sp")]:
        ways = paths(sport)

        def piece(key, name, es, shape, material="steel", fig="12", group="systems"):
            shared = key in ("middle-pipe", "rear-pipe", "front-silencer")
            node = "exhaust-" + key + ("-ford" if shared else "-" + suffix)
            return Part(
                node,
                VERSIONS if shared else versions,
                name,
                es,
                shape,
                material,
                source=(
                    "Ford pp. 172–174, 249–250. Measured mounting points, bends and sections estimated."
                    + (" SP pairing inferred from engine-sp-1979-headers and bay-sp-early-chrome-headers." if sport else "")
                ),
                catalogue=[(247 if fig in ("48", "49") else 172, fig)],
                id="exhaust-" + key,
                group=group,
            )

        def pipe(key):
            bore, path = ways[key]
            if key.startswith("port"):
                path = path.copy()
                path = np.vstack([path[0] + OUT_STEP, path[np.linalg.norm(path - path[0], axis=1) > 12]])
            return tube(path, bore / 2 + 1.6, 20, bend=5)

        yield piece(
            "front-flange",
            "Outlet flanges, gasket and fasteners",
            "Bridas de salida con junta y fijaciones",
            coupling(sport),
            fig="3",
        )
        if sport:
            yield piece(
                "headers",
                "Paired exhaust headers",
                "Múltiple de escape tubular",
                merge(*(pipe(f"port{i}") for i in range(1, 5))),
                "painted steel tube",
                "48",
                "accessories",
            )
            yield piece("front-collector", "Twin downpipe", "Bajada doble", merge(pipe("pair14"), pipe("pair23")), fig="49")
        yield piece("front-pipe", "Front pipe", "Caño de escape delantero", pipe("front"), fig="1")
        if not sport:
            for i, key in enumerate(("front", "middle")):
                path = ways[key][1]
                axis = unit(path[-1] - path[-2])
                yield Part(
                    f"exhaust-clamp-{i + 1}",
                    VERSIONS,
                    "U-bolt clamp",
                    "Abrazadera en U",
                    clamp(path[-1] - axis * 42, axis),
                    "steel",
                    source="Ford p. 172, detail B. Locations estimated.",
                    catalogue=[(172, "10")],
                    id="exhaust-clamp",
                    group="systems",
                )
            yield piece(
                "front-silencer",
                "Front silencer",
                "Silenciador delantero",
                box_with_necks(FRONT, ways, "front", "middle"),
                fig="11",
            )
            yield piece("middle-pipe", "Middle pipe", "Caño intermedio", pipe("middle"), fig="11")
            yield piece("rear-pipe", "Over-axle pipe", "Caño sobre el puente trasero", pipe("arch"))
        yield piece(
            "rear-silencer",
            "Rear silencer",
            "Silenciador trasero",
            box_with_necks(REAR_SP if sport else REAR, ways, "arch", "tail"),
        )
        yield piece("tail-pipe", "Tailpipe", "Caño de salida", tail(sport, ways["tail"][1]))


def flow_table():
    """Lengths are arc lengths of the exported lines. Volumes exclude estimated end dishes and skin."""

    def row(diameter, path, box_size=None):
        line = np.round(np.asarray(path) / 1000, 5)
        data = dict(
            length=round(float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()), 6),
            diameter=diameter / 1000,
            points=line.tolist(),
        )
        if box_size:
            a, b, (w, h) = box_size
            # [e] 1 mm wall and two 11 mm dishes. Baffles unknown.
            data["volume"] = round(float(np.pi * (w - 1) * (h - 1) * (np.linalg.norm(np.subtract(a, b)) - 22) * 1e-9), 7)
        return data

    table = {
        "units": "Car frame, metres. Diameter is internal. Volumes in cubic metres.",
        "source": "Ford pp. 172–174, 249–250 and measured accessories and systems. Estimated bores, hidden bends and gross internal volumes. Intake runs from the head to the plenum.",
        "versions": {v: "sp" if v in SP else "standard" for v in VERSIONS},
    }
    intake = A.INTAKE
    table["intake"] = {
        f"port{i}": row(40, A.to_car(curve_path([(intake["face"], intake["port_y"], z), (86, intake["port_y"], z), *path])))
        for i, (z, path) in enumerate(zip(intake["ports"], intake["runners"]), 1)
    }
    for sport, key in [(False, "standard"), (True, "sp")]:
        boxes = {"frontBox": FRONT, "rearBox": REAR_SP if sport else REAR}
        ways = paths(sport)
        pieces = {name: row(diameter, path, boxes.get(name)) for name, (diameter, path) in ways.items()}
        routes = {}
        for i in range(1, 5):
            branch = ["pair23"] if i in (2, 3) else ["pair14"] if sport else []
            route = [
                f"port{i}",
                *branch,
                *([] if sport else ["outlet"]),
                "front",
                "frontBox",
                "middle",
                "arch",
                "rearBox",
                "tail",
            ]
            for a, b in zip(route, route[1:]):
                assert pieces[a]["points"][-1] == pieces[b]["points"][0]
            routes[str(i)] = route
        table[key] = dict(routes=routes, pieces=pieces)
    return table


if __name__ == "__main__":
    Path(__file__).with_suffix(".json").write_text(json.dumps(flow_table(), ensure_ascii=False) + "\n")
