"""Steering wheels seen from the driver. Positive z comes towards the driver."""

from kit import *
from column import COLUMN

# The measured wheel and the switches use the same column frame [m].
FACE_OF_WHEEL = Frame(M.COLUMN_AT, x=-COLUMN.way(1, 0, 0), z=-COLUMN.way(0, 0, 1))
BLACK, BRIGHT = "black plastic", "bright trim"


def rim(width, height, grip, seam=False):
    # The seam stands proud on the inside of the leather cover [p SP79-9].
    a = np.arange(88) * 2 * np.pi / 88
    b = np.arange(16) * 2 * np.pi / 16
    section = grip / 2 * np.c_[np.cos(b), np.sin(b)]
    if seam:
        section = np.insert(section, 8, [[-grip / 2, 2], [-grip / 2 - 1.4, 1]], axis=0)
        section[10] = [-grip / 2 - 1.4, -1]
        section = np.insert(section, 11, [-grip / 2, -2], axis=0)
    return loft(
        [
            np.c_[
                (width / 2 - grip / 2 + section[:, 0]) * np.cos(t),
                (height / 2 - grip / 2 + section[:, 0]) * np.sin(t),
                section[:, 1],
            ]
            for t in a
        ],
        closed_path=True,
    )


def spoke(stations):
    """Across, height, depth, width and thickness at each station, from the pad out."""
    rows = []
    for x, y, z, w, h in stations:
        corners = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]) / 2
        section = round_corners(corners, h * 0.45, 4)
        rows.append(np.c_[np.full(len(section), x), section + [y, z]])
    return loft(rows)


def badge(z):
    # The script follows the seven strokes of front/steering.py, horn_oval [m].
    strokes = [
        [(25, 32), (17, 24), (12, 25), (15, 33), (23, 38), (37, 38), (56, 36), (70, 40)],
        [(39, 37), (32, 30), (25, 18), (16, 5), (7, 2), (4, 8), (10, 16)],
        [(20, 19), (31, 22), (41, 25), (42, 29), (39, 26), (41, 21)],
        [(45, 20), (39, 19), (31, 9), (32, 3), (38, 3), (46, 13), (46, 19), (49, 14), (54, 17)],
        [(51, 15), (56, 19), (56, 14), (49, 2), (59, 15), (66, 20), (65, 15), (67, 11), (74, 16)],
        [(86, 16), (82, 20), (74, 16), (68, 7), (70, 2), (78, 6), (84, 15)],
        [(98, 32), (89, 21), (80, 6), (82, 2), (91, 10)],
    ]
    letters = [tube([((x - 50) * 0.21, (y - 20) * 0.19, z + 2.1) for x, y in line], 0.38, 6) for line in strokes]
    oval = cylinder(1, z - 1, z + 1, 36).scale((16, 6.5, 1))
    enamel = cylinder(1, z, z + 2, 36).scale((14.8, 5.4, 1))
    return {BRIGHT: merge(oval, *letters), "blue enamel": enamel}


def early(version):
    # The manual gives 375 by 350 [M 309]. The grips and pad are scaled from the
    # instrument window [p TaunusL74-Tablero, TaunusGXL74-Tablero, TaunusGT75-Tablero].
    gt = version == GT75
    ring = rim(380, 355, 24 if gt else 17)
    arm = spoke([(116, -47, -34, 30, 18), (148, -58, -29, 24, 16), (168, -65, 0, 20, 12)])
    # The insert follows the two unequal slopes of the pad [c 175, figs 7–10].
    pad = outline([(0, -26), (139, -74), (151, -44), (0, 24), (-151, -44), (-139, -74)], [43, 9, 9, 60, 9, 9])
    body = plate(pad, -49, -19, 3, 3)
    border = plate(grown(pad, -5), -22, -17)
    insert = grown(pad, -9)
    face = plate(insert, -19, -14)
    shapes = {BLACK: merge(body, arm, arm.mirrored())}
    if gt:
        # The eight dark cups are blind [p test-GT75-dash].
        cups = []
        for side in (-1, 1):
            for x, r in [(35, 9), (62, 7), (87, 5.5), (112, 4)]:
                centre = (side * x, -1 - 0.39 * x, 0)
                face -= cylinder(r, -18, -12, 20).translate(centre)
                cups.append(
                    turned([(0, -18), (r, -18), (r, -15), (r - 1, -15), (r - 2, -16), (0, -16)], 20).translate(centre)
                )
        shapes.update({"black leather": ring, "polished aluminium": face, "black rubber": merge(border, *cups)})
    else:
        shapes[BLACK] = merge(shapes[BLACK], ring)
        shapes[BRIGHT] = border
        if version == GXL:
            shapes["light veneer"] = face
        else:
            # Fine ribs run along the two arms [p test-L77-dash].
            ribs = [
                plate(
                    insert ^ outline([(-130, y - 51), (0, y), (130, y - 51), (130, y - 50), (0, y + 1), (-130, y - 50)]),
                    -15,
                    -13,
                )
                for y in range(-12, 13, 4)
            ]
            shapes["brushed aluminium"] = face
            shapes[BRIGHT] = merge(border, *ribs)
    return shapes


def sport(late):
    # Diameters and plate proportions from SP81-2 and SP79-9, relative to the 315 mm window.
    shapes = {"black leather": rim(380, 380, 29 if late else 30, True)}
    if late:
        pad = plate(rect(-79, 79, -55, 55, 21), -54, -20, 13, 9, 4)
        arms = []
        for stations in (
            [(65, 33, -37, 43, 24), (92, 33, -29, 32, 20), (147, 42, -5, 30, 19), (169, 44, 0, 39, 21)],
            [(58, -35, -35, 49, 24), (88, -61, -22, 38, 21), (129, -91, -6, 35, 19), (145, -99, 0, 43, 21)],
        ):
            arm = spoke(stations)
            arms.extend([arm, arm.mirrored()])
        shapes[BLACK] = merge(pad, *arms)
        radius, z = 44, -17
    else:
        # The Sandrini has pressed recesses in flat tapered arms [p SP79-9, test-SP80-wheel].
        radius, z = 54, -22
        arm = plate(outline([(29, -36), (148, -21), (148, 21), (29, 36)], 4), -35, -25, 1)
        inset = outline([(62, -11), (125, -7), (125, 7), (62, 11)], 3)
        arm -= plate(inset, -28, -24)
        end = spoke([(140, 0, -30, 40, 8), (151, 0, -27, 40, 12), (162, 0, -8, 40, 14), (176, 0, 0, 47, 16)])
        metal = merge(arm, end)
        angles = (0, 180, -90)
        shapes["black painted steel"] = merge(
            *(
                metal.moved(Frame((0, 0, 0), z=(0, 0, 1), x=(np.cos(np.radians(a)), np.sin(np.radians(a)), 0)).axes)
                for a in angles
            )
        )
        shapes[BLACK] = merge(*(plate(inset, -30, -26.5).rotate((0, 0, a)) for a in angles))
    # The six socket heads surround the horn button [c 175, figs 11–13].
    screws = []
    for t in np.arange(6) * np.pi / 3:
        screw = cylinder(5, z - 1, z + 2, 14, 1) - cylinder(2.5, z, z + 3, 6)
        screws.append(screw.translate(((radius - 8) * np.sin(t), (radius - 8) * np.cos(t), 0)))
    shapes["steel"] = merge(*screws)
    shapes["black rubber"] = merge(cylinder(radius, z - 12, z, 40, 2), cylinder(21, z - 1, z + 6, 36, 2))
    shapes.update(badge(z + 6))
    shapes[BRIGHT] = merge(shapes[BRIGHT], turned([(20, z), (24, z), (24, z + 4), (23, z + 5), (20, z + 5)], 36))
    return shapes


def late_l():
    # The centre rises slightly above both broad arms [p volante_L, interiorL-01].
    arm = spoke([(52, 0, -39, 76, 27), (81, -4, -33, 58, 23), (147, -19, -5, 49, 19), (175, -21, 0, 63, 20)])
    pad = plate(rect(-76, 76, -47, 47, 16), -54, -20, 10, 8, 3)
    return {BLACK: merge(rim(390, 390, 24), arm, arm.mirrored(), pad), **badge(-20)}


def parts():
    # The back of the boss ends just before the column tube. The bore clears
    # the shaft and its M16 nut [m front/steering.py, c 176 fig 5].
    hub = turned(
        [
            (0, -53),
            (15, -53),
            (15, -82),
            (11.4, -82),
            (11.4, -87),
            (24, -87),
            (24, -98),
            (28, -98),
            (30, -69),
            (37, -39),
            (37, -32),
            (0, -32),
        ]
    )
    # It reaches back to the column's cover, as on the measured car [m front/measurements.py, WHEEL_COLLAR].
    ends = 2.5 - M.COVER_FROM
    collar = turned([(33, -38), (37.5, -38), (36, ends + 1.5), (34.5, ends), (33, ends)], 40)
    for version, key, name, photo, figures in [
        (L74, "l", "L, 1974–80", "TaunusL74-Tablero and test-L77-dash", (4, 7, 9, 10)),
        (GXL, "gxl", "GXL, 1974–80", "TaunusGXL74-Tablero and test-GXL74-dash", (4, 7, 9, 10)),
        (GT75, "gt", "GT, 1975–80", "TaunusGT75-Tablero and test-GT75-dash", (4, 8)),
        (SP79, "sp79", "GT SP, 1979–80", "SP79-9 and test-SP80-wheel", (4, 11, 12, 13)),
        (L81, "l81", "L, 1981–84", "volante_L and interiorL-01", (4,)),
        (SP81, "sp81", "GT SP, 1981–83", "SP81-2 and volanteSP", (4, 11, 12, 13)),
    ]:
        shapes = early(version) if version in (L74, GXL, GT75) else late_l() if version == L81 else sport(version == SP81)
        shapes[BLACK] = merge(shapes[BLACK], hub, collar)
        yield Part(
            "steering-wheel-" + key,
            (version,),
            "Steering wheel of the " + name,
            "Volante del " + name,
            {m: FACE_OF_WHEEL.put(s) for m, s in shapes.items()},
            id="steering-wheel",
            exact="photo",
            source=f"Rim, spokes and pad from {photo}. Depth estimated on the measured column. Ford catalogue pp. 175–176.",
            catalogue=[(175, n) for n in figures],
        )
