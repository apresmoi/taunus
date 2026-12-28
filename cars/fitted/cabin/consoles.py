"""Fittings on the transmission tunnel of the four-speed cars."""

from itertools import pairwise

from kit import (
    CONSOLE,
    EARLY,
    GHIA,
    GHIAS,
    GT75,
    GT81,
    GXL,
    L74,
    L81,
    MEASURED,
    SP79,
    SP81,
    Frame,
    M,
    Mesh,
    Part,
    as_solid,
    box,
    cylinder,
    grown,
    loft,
    lru_cache,
    merge,
    np,
    outline,
    plate,
    rect,
    resample,
    slot,
    turned,
    turning,
)

# isort: split
# Import after kit adds the measured interior to the module path.
from console import face_shape, floor_y, soft_ring

BARE = (L74, GXL)
SPORT = (SP79, SP81)
WOOD = (GHIA, GHIAS)
TRAY = (GT75, SP79, SP81, L81)


def stick():
    """Keep the ball, bends and foot exactly where the drivetrain puts them [m]."""
    import trimesh

    scene = trimesh.load_scene(MEASURED.parent / "drivetrain/drivetrain.glb", process=False)
    pose, key = scene.graph["gear-lever"]
    mesh = scene.geometry[key]
    return Mesh(trimesh.transform_points(mesh.vertices, pose) * 1000, mesh.faces)


# The stick ends at (-3,584,291), with its last bend at (-2,556,301) [m].
GRIP = Frame((-3, 584, 291), x=(-1, 0, 0), z=(0, 1, -0.29))


def pattern():
    """The four-speed gate is inferred [e]. Reverse lies to the left of first."""
    bars = [rect(-10.5, 10.5, -0.6, 0.6)]
    for x in (-10, 0, 10):
        bars.append(rect(x - 0.6, x + 0.6, 0 if x < 0 else -5, 5))
    # The numerals are 6 mm high on the flat crown [e].
    for x, y, strokes in [
        (-10, 9, [(0, 0), (0, 6), (4, 6), (4, 3), (0, 3), (1, 3), (4, 0)]),
        (0, 9, [(0, 4), (2, 6), (2, 0)]),
        (10, 9, [(0, 6), (4, 6), (4, 0), (0, 0)]),
        (10, 9, [(1, 3), (4, 3)]),
        (0, -9, [(0, 6), (4, 6), (4, 3), (0, 3), (0, 0), (4, 0)]),
        (10, -9, [(0, 6), (0, 3), (4, 3), (4, 6), (4, 0)]),
    ]:
        p = np.asarray(strokes) + (x - 2, y - 3)
        bars.extend(slot(a, b, 0.52, 6) for a, b in pairwise(p))
    return plate(sum(bars[1:], bars[0]), 0, 1)


def knob(style):
    # The diameters and tapers are estimated from the lever in each picture [e].
    profiles = {
        "pear": [(10, -5), (12, -2), (13, 6), (17, 17), (23, 29), (25, 37), (24, 44), (21, 49), (18, 50)],  # [p TaunusGT74-3]
        "round": [(12, -5), (14, -2), (15, 10), (20, 16), (25, 25), (26, 33), (25, 40), (22, 45), (18, 47)],  # [p interiorGT83-01]
        "sp": [(12, -5), (15, -2), (16, 19), (19, 39), (25, 58), (26, 65), (24, 69), (19, 71)],  # [p test-SP80-console]
    }
    profile = profiles[style]
    h = profile[-1][1]
    body = turned([(0, -5), *profile, (0, h)], 28) - cylinder(6.4, -6, 2, 16)
    if style == "sp":
        return {"brushed aluminium": body}
    return {"black plastic": body, "white print": pattern().translate((0, 0, h))}


def plan(x, z, w, length, cut, steps=5):
    """Rounded rectangle in plan, given half widths."""
    return soft_ring(np.array([[-w, -length], [w, -length], [w, length], [-w, length]]), cut, steps) + (x, z)


def row(plan, y):
    return np.c_[plan[:, 0], np.broadcast_to(y, len(plan)), plan[:, 1]]


def along_sides(p, steps):
    """Sample the long edges too, to follow the rise of the carpet and tray."""
    a, b, c, d = np.split(p, 4)
    return np.vstack((a, b, np.linspace(b[-1], c[0], steps)[1:-1], c, d, np.linspace(d[-1], a[0], steps)[1:-1]))


def foot(plan):
    return row(plan, floor_y(*plan.T) - 3)  # Sink the edge into the pile [m, e].


def bellows():
    # The flat foot extends beyond the measured carpet opening at z 240 to 382 [m].
    # Four soft steps above the carpet flange [p test-L77-tunnel, test-GXL74-dash, c 191].
    base = plan(0, 311, 85, 82, 16)
    rows = [foot(base), row(base, 432)]
    for i in range(4):
        w, y = 70 - 14 * i, 433 + 18 * i
        for dr, dy in ((-3, 0), (0, 4), (-1, 9), (-5, 12), (-17, 16)):
            rows.append(row(plan(0, 311 + i * 2, w + dr, w + dr, 13), y + dy))
    for r, y in ((13, 507), (13, 519), (11, 522)):
        rows.append(row(plan(1, 316 - (y - 500) * 0.27, r, r, 2 * r), y))
    return loft(rows)


def vinyl():
    # The hem follows the tray [e]. Its neck follows the last bend of the stick [m].
    # The vinyl gathers in loose diagonal folds under a bright ferrule [p test-SP80-console].
    base = plan(-3, 315, 73, 74, 22)
    base = resample(np.vstack((base, base[:1])), 16)[:-1]
    a = np.arctan2(base[:, 1] - 315, base[:, 0] + 3)
    rows = []
    for t in np.linspace(0, 1, 18):
        swell = np.sin(np.pi * t)
        width = np.interp(t, [0, 0.13, 0.34, 0.51, 0.72, 0.92, 1], [1, 0.95, 0.78, 0.48, 0.38, 0.1, 0.035])
        fold = 10 * np.sin(4 * a + 5 * t) + 5 * np.sin(7 * a - 4 * t) + 6 * np.cos(13 * t + 2 * np.sin(a))
        radius = 11 * (1 - width) + width * np.linalg.norm(base - (-3, 315), axis=1) + swell * fold
        y = 444 + 112 * t + 4 * t**6 * np.sin(a) + swell * (8 * np.sin(3 * a + 3 * t) + 4 * np.sin(6 * a))
        rows.append(np.c_[-3 + radius * np.cos(a), y, 315 - 14 * t + 11 * swell + radius * np.sin(a)])
    collar = Frame((-2, 556, 301), z=(0, 1, -0.32))
    return {"black vinyl": loft(rows), "chromed metal": collar.put(cylinder(15, -3, 6, 28, 2))}


def brake_boot():
    # Step widths and sleeve sections between the pivot and grip are estimates [e].
    # The base covers the carpet cut-out. Follow the measured pressed arm up to its grip [m, p test-L77-tunnel].
    base = along_sides(plan(-20, -52, 50, 105, 20), 13)
    rows = [foot(base)]
    for inset, y in [(0, 440), (3, 444), (8, 445), (8, 450), (12, 454), (17, 455), (18, 463), (23, 469), (28, 471)]:
        rows.append(row(along_sides(plan(-20, -52, 50 - inset, 105 - inset, 20), 13), y))
    rings = []
    for z, x, y, w, h in [
        (-126, -18, 459, 18, 10),
        (-108, -17, 462, 22, 14),
        (-83, -14, 465, 23, 16),
        (-25, -10, 466, 21, 16),
        (22, -11, 468, 18, 14),
        (72, -17, 471, 16, 12),
        (99, -24, 478, 15, 11),
        (105, -26, 479, 14, 10),
    ]:
        section = plan(x, y, w, h, 10)
        rings.append(np.c_[section, np.full(len(section), z)])
    return as_solid(loft(rows)) + as_solid(loft(rings))


def tray():
    # The two rolled lips and the shallow well run right round the tray [c 110,111, p SP79-5].
    # Depth, edge radii and rise towards the bulkhead are estimated [e].
    # The rear lip clears the handbrake button at z 213.5 [m]. The nose widens slightly [e].
    def edge(inset):
        return along_sides(
            soft_ring(
                np.array(
                    [[-97 + inset, 218 + inset], [91 - inset, 218 + inset], [97 - inset, 624 - inset], [-113 + inset, 624 - inset]]
                ),
                26,
                7,
            ),
            22,
        )

    rows = [foot(edge(5))]
    for inset, y in [(5, 450), (1, 454), (0, 471), (2, 475), (6, 477), (12, 477), (16, 474), (17, 455), (22, 449), (27, 448)]:
        p = edge(inset)
        rows.append(row(p, y + np.clip((p[:, 1] - 436) * 0.115, 0, 22)))
    # The divider retaining the gaiter separates it from the open pocket [c 110, p test-SP80-console].
    divider = box(-86, 75, 442, 463, 394, 403, 3)
    return merge(loft(rows), divider, crease=65)


# The raised ends are scaled to the 54 mm instruments [m, p test-SP80-console, interiorL-01].
PANEL = Frame((-7, 459, 545), x=(-1, 0, 0), z=(0, 0.45, -1))
CLOCK = Frame((-7, 459, 545), z=(0.13, 0.65, -1), y=(0, 1, 0))


def nose(frame, high):
    # The back of the moulding falls away towards the bulkhead [e, c 110].
    shape = rect(-84, 84, -6, high, 13)
    wedge = plate(shape, -70, 0, 3)
    cut = Frame((0, 0, 0), x=(0, 1, 0), y=(0, 0, 1)).put(plate(outline([(-20, -80), (120, -80), (120, -9), (-20, -49)]), -100, 100))
    return frame.put(wedge - cut)


@lru_cache
def dial(oil):
    # Bright rolled ring, white scale, coloured pointer and centre button [p test-GhiaS82-07, SP79-5].
    rim = turned([(23, 0), (27, 0), (28, 2), (27, 5), (25, 6), (23, 5)], 32)
    ticks = [box(-0.75, 0.75, 14 if i % 3 == 0 else 18, 21, 1, 2).rotate((0, 0, i * 13)) for i in range(-6, 7)]
    # The lower dial carries the unit, simplified to V or a small oil can [e].
    if oil:
        ticks.extend([box(-5, 3, -13, -8, 1, 2), box(-1, 1, -8, -6, 1, 2), box(-3, 3, -7, -6, 1, 2), box(3, 7, -10, -8, 1, 2)])
    else:
        ticks.extend(box(-0.8, 0.8, 0, 7, 1, 2).rotate((0, 0, a)).translate((0, -14, 0)) for a in (-25, 25))
    needle = plate(outline([(-1.4, -5), (1.4, -5), (0.7, 17), (-0.7, 17)]), 2, 3).rotate((0, 0, 48 if oil else -12))
    return {
        "bright trim": rim,
        "black plastic": merge(cylinder(24, -2, 1), cylinder(3, 3, 4, 16)),
        "white print": merge(*ticks),
        f"yellow print @{'oil' if oil else 'volts'}": needle,
    }


def clock():
    # Recessed display with a bright surround. The indicated time is illustrative [e].
    rim = rect(-38, 38, -20, 20, 3)
    marks = []
    for x, segments in zip((-23, -10, 10, 23), ("bc", "abdeg", "bc", "abcdfg")):
        for segment, (u, v, w, h) in zip(
            "abcdefg", [(0, 10, 4, 1), (4, 5, 1, 4), (4, -5, 1, 4), (0, -10, 4, 1), (-4, -5, 1, 4), (-4, 5, 1, 4), (0, 0, 4, 1)]
        ):
            if segment in segments:
                marks.append(box(x + u - w, x + u + w, v - h, v + h, 3, 4))
    marks.extend(box(-1, 1, y - 1, y + 1, 3, 4) for y in (-4, 4))
    return {
        "bright trim": plate(rim - grown(rim, -2), 0, 5),
        "black plastic": plate(grown(rim, -2), -3, 3),
        "green plastic": merge(*marks),
    }


def ghia():
    # The measured shell defines the perimeter, the spacing within it is estimated [m, e].
    # Both windows share a charcoal escutcheon. The right window has three keys [p test-GhiaS82-07].
    plate_shape = grown(face_shape(), -M.CONSOLE_RIM)
    bezel = rect(-80, 108, 77, 139, 5)
    window = rect(29, 94, 96, 130, 2)
    keys = [box(x - 8, x + 8, 82, 94, 3, 10, 1) for x in (41, 62, 83)]
    return {
        "red veneer": plate(plate_shape, -5, 0, 1),
        "dark grey plastic": plate(bezel - window, 0, 3, 1),
        "black plastic": merge(plate(window, 0, 1), *keys),
        "white print": merge(*(box(x - 4, x + 4, 88, 89, 10, 11) for x in (41, 62, 83))),
    }


def parts():
    yield Part(
        "gear-lever-four",
        (*EARLY, L81, *WOOD, GT81, SP81),
        "Gear lever",
        "Palanca de cambios",
        stick,
        "chromed metal",
        "scan",
        "Measured drivetrain gear-lever, also used here for the four-speed boxes.",
        [(191, "1")],
        id="gear-lever",
    )
    for style, versions, photo in [
        ("pear", (*BARE, GT75), "test-L77-tunnel and TaunusGT74-3"),
        ("round", (L81, *WOOD, GT81, SP81), "interiorGT83-01 and SP81-6"),
        ("sp", (SP79,), "test-SP80-console"),
    ]:
        yield Part(
            "gear-knob-" + style,
            versions,
            "Gear knob",
            "Perilla de la palanca de cambios",
            knob(style),
            exact="photo",
            source=photo + ". Profile estimated. Reverse left of first is inferred on the black knobs.",
            catalogue=[(191, "3")],
            id="gear-knob",
            place=GRIP,
        )
    yield Part(
        "gear-lever-boot-bellows",
        BARE,
        "Rubber gear lever boot",
        "Fuelle de palanca de cambios",
        bellows,
        "black rubber",
        "photo",
        "Four folds in test-L77-tunnel and test-GXL74-dash.",
        [(191, "4")],
        id="gear-lever-boot",
    )
    yield Part(
        "gear-lever-boot-vinyl",
        TRAY,
        "Vinyl gear lever boot",
        "Guardapolvo de palanca de cambios",
        vinyl,
        crease=68,
        exact="photo",
        source="Gathered vinyl in test-SP80-console and TaunusGT74-3. Inferred for the L.",
        catalogue=[(110, "H3.10")],
        id="gear-lever-boot",
    )
    yield Part(
        "handbrake-cover-early",
        EARLY,
        "Handbrake cover",
        "Cubierta de palanca de freno de mano",
        brake_boot,
        "black rubber",
        "photo",
        "test-L77-tunnel, fitted to the measured lever.",
        id="handbrake-cover",
    )
    yield Part(
        "console-tray",
        TRAY,
        "Centre console",
        "Consola",
        tray,
        "grained black",
        "photo",
        "Tray in test-SP80-console and SP79-5. Length and plain GT nose estimated from catalogue page 110.",
        [(110, "1")],
        id="console",
    )
    for suffix, versions, frame, high, photo in [
        ("sp", SPORT, PANEL, 81, "test-SP80-console"),
        ("l", (L81,), CLOCK, 58, "interiorL-01"),
    ]:
        yield Part(
            "console-front-" + suffix,
            versions,
            "Console front",
            "Frente de consola",
            nose(frame, high),
            "black plastic",
            "photo",
            photo + ". Angle and depth estimated.",
            [(110, "1")],
            id="console-front",
        )
    yield Part(
        "console-front-ghia",
        WOOD,
        "Console front",
        "Frente de consola",
        ghia,
        exact="photo",
        source="test-GhiaS82-07 and interior1. Measured opening, estimated switch panel.",
        catalogue=[(110, "10")],
        id="console-front",
        place=CONSOLE,
    )
    for suffix, versions, frame in [("ghia", WOOD, CONSOLE.moved(14, 42, 0)), ("sp", SPORT, PANEL.moved(0, 39, 0))]:
        for oil, key, name, es in [
            (True, "oil-pressure-gauge", "Oil pressure gauge", "Manómetro de presión de aceite"),
            (False, "charge-lamp", "Voltmeter", "Voltímetro"),
        ]:
            yield Part(
                key + "-" + suffix,
                versions,
                name,
                es,
                dial(oil),
                exact="photo",
                source="test-GhiaS82-07 and SP79-5. Measured diameter, order and scales estimated.",
                catalogue=[(59, "47" if oil else "49")],
                id=key,
                place=(at := frame.moved(-41 if oil else 41, 0, 0)),
                # The outer marks stand at 78 degrees [e].
                moves={"oil": turning(at, (0, 0), 48, [(0, 78), (6, -78)])} if oil else {"volts": turning(at, (0, 0), -12, [(8, 78), (16, -78)])},
            )
    for suffix, versions, frame in [("l", (L81,), CLOCK.moved(0, 28, 0)), ("ghia", WOOD, CONSOLE.moved(-30, 108, 3))]:
        yield Part(
            "clock-" + suffix,
            versions,
            "Quartz clock",
            "Reloj de cuarzo",
            clock,
            exact="photo",
            source="interiorL-01 and test-GhiaS82-07. Display estimated.",
            catalogue=[(59, "53"), (59, "54")],
            id="clock",
            place=frame,
        )
