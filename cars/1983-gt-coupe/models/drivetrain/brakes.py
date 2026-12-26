"""Rear drum brakes and the handbrake.

Wheel parts are drawn about the wheel's axle for the driver's side: x outwards from the car's middle, y up, z forwards,
origin on the axle's line at the car's middle. The handbrake is drawn in the car's frame.
"""
import numpy as np

import measurements as M
from shapes import TAU, bolt, box, cut, cylinder, hull, loft, outline, prism, pull_spring, put, ring_points, rod, skin, smooth_path, swept, turned, union, wire

ABOUT_X = np.array([[0, 0, 1.0, 0], [1, 0, 0, 0], [0, 1.0, 0, 0]])       # z becomes x, x becomes y, y becomes z
SHOE_X = M.WHEEL_FACE - 11 - 1 - M.DRUM_FRICTION / 2 - 3                 # middle of the shoes, a little inside the middle of the friction face
R = M.DRUM_D / 2
AXLE = np.array(M.AXLE_AT)
PIN = (78, 58)                                                            # y, z of the pin through shoe and levers


def drum():
    """About z, open towards -z."""
    a, b = M.DRUM_EDGE, M.WHEEL_FACE
    f1 = b - 11
    f0 = f1 - M.DRUM_FRICTION                                             # the friction face runs from f0 to f1
    profile = [(R + 1.5, a), (R + 13, a), (R + 13, a + 4), (R + 8, a + 6), (R + 8, a + 20), (R + 11, a + 22), (R + 11, a + 29), (R + 8, a + 31), (R + 8, b - 7), (R + 2, b), (0, b), (0, b - 7),
               (R - 3, b - 7), (R, f1), (R, f0), (R + 1.5, f0 - 1)]
    body = turned(profile, 88)
    pads = [box(R + 4, R + 11.5, -7, 7, a + 31, b - 5).rotate((0, 0, 60 * k)) for k in range(6)]
    holes = [cylinder(M.DRUM_BORE / 2, b - 20, b + 1, 44)]
    holes += [cylinder(6.6, b - 20, b + 1, 18).translate((M.STUD_CIRCLE / 2, 0, 0)).rotate((0, 0, 90 * k)) for k in range(4)]
    holes += [cylinder(4, b - 20, b + 1, 14).translate((M.STUD_CIRCLE / 2, 0, 0)).rotate((0, 0, 45 + 180 * k)) for k in range(2)]
    return cut(union([body, *pads]), holes)


def back_plate():
    """Pressed plate, about z, with x up and y forwards. Its rim forms a channel into which the drum's edge dips."""
    a, x1, t = M.DRUM_EDGE, M.TUBE_FLANGE[1], 1.8
    flat = a - 3.5                                                        # [p] the inspection hole's edge lies at 693
    sheet = turned([(41, x1 + .2), (76, x1 + .2), (87, flat), (106, flat), (111, a - 6), (R + 16, a - 6), (R + 16, a + 6), (R + 14.4, a + 6), (R + 14.4, a - 6 + t), (112, a - 6 + t), (107, flat + t), (86.4, flat + t),
                    (75.4, x1 + .2 + t), (41, x1 + .2 + t)], 64)
    pads = [cylinder(8, flat, SHOE_X - M.SHOE_W / 2 + .9, 18).translate((101 * np.cos(q), 101 * np.sin(q), 0)) for q in np.radians((52, 90, 128, -52, -90, -128))]
    seat = box(M.CYLINDER_Y - 17, M.CYLINDER_Y + 13, -31, 31, a - 5, a + 3)
    anchor = union([box(M.ANCHOR_Y - 13, M.ANCHOR_Y + 11, -26, 26, a - 5, a + 6), box(M.ANCHOR_Y - 13, M.ANCHOR_Y + 11, -26, 26, SHOE_X + 6, SHOE_X + 10), *[cylinder(8, a - 7, SHOE_X + 12, 20).translate((M.ANCHOR_Y, z, 0)) for z in (-14, 14)]])
    q = np.radians(M.PLATE_HOLE[1])
    hole = cylinder(8, a - 30, a + 5, 18).translate((M.PLATE_HOLE[0] * np.sin(q), M.PLATE_HOLE[0] * np.cos(q), 0))
    cy, cz = np.array(M.BRAKE_CABLE_IN)[1:] - AXLE[1:]
    entry = cylinder(9, a - 22, a, 20).translate((cy, cz, 0))
    holes = [cylinder(2.1, a - 20, a + 10, 8).translate((4, s * (R - 22), 0)) for s in (-1, 1)] + [box(M.CYLINDER_Y - 10, M.CYLINDER_Y + 10, -19, 10, a - 20, a + 10)]
    holes += [cylinder(5.2, x1 - 2, x1 + 6, 14).translate((p, s, 0)) for p in (-29, 29) for s in (-57, 57)]
    return cut(union([sheet, *pads, seat, anchor, entry]), hole, holes, cylinder(5, a - 40, a + 10, 14).translate((cy, cz, 0)))


def shoe():
    """The leading shoe: web and rim with its lining riveted on; it lies towards +y, x is up. The other one is turned about x."""
    half, w = np.radians(M.SHOE_ARC / 2), M.SHOE_W / 2
    ro, ri = R - .5, R - .5 - M.LINING
    fan = lambda r0, r1, a0, a1, n=30: outline([(r1 * np.sin(q), r1 * np.cos(q)) for q in np.linspace(a0, a1, n)] + [(r0 * np.sin(q), r0 * np.cos(q)) for q in np.linspace(a1, a0, n)])
    lining = fan(ri, ro, -half, half).extrude(M.SHOE_W).translate((0, 0, -w))
    rim = fan(ri - 2.6, ri, -half - .16, half + .16).extrude(M.SHOE_W - 2).translate((0, 0, -w + 1))
    # web: a sickle whose upper end meets the wheel cylinder and whose lower end meets the anchor
    y0, y1 = M.CYLINDER_Y, M.ANCHOR_Y
    outer_arc = [((ri - 1.5) * np.sin(q), (ri - 1.5) * np.cos(q)) for q in np.linspace(half + .16, -half - .16, 26)]
    inner_arc = [((ri - 27) * np.sin(q), (ri - 27) * np.cos(q)) for q in np.linspace(-half * .92, half * .92, 20)]
    web = outline([(y0 + 8, 33), (y0 - 8, 33), *[p for p in reversed(inner_arc)], (y1 + 8, 22), (y1 - 9, 22), *reversed(outer_arc)], 1.5)
    web = web.extrude(3.2).translate((0, 0, -1.6))
    slot = [cylinder(5.6, -5, 5, 18).translate((*PIN, 0))] + [cylinder(3, -5, 5, 12).translate(((ri - 17) * np.sin(q), (ri - 17) * np.cos(q), 0)) for q in (-.72, .62)]
    rivets = [put(cylinder(2.4, 0, M.LINING - 1.6, 8), (ri * np.sin(q), ri * np.cos(q), z), (np.sin(q), np.cos(q), 0)) for q in np.linspace(-half * .86, half * .86, 6) for z in (-12, 12)]
    sinks = [put(cylinder(4.4, M.LINING - 1.6, M.LINING + 5, 10), (ri * np.sin(q), ri * np.cos(q), z), (np.sin(q), np.cos(q), 0)) for q in np.linspace(-half * .86, half * .86, 6) for z in (-12, 12)]
    return union([lining - union(sinks), rim, web - union(slot), *rivets])


def wheel_cylinder():
    """In the wheel's frame: a barrel on a round foot with two ears, a piston and a rubber cap at either end."""
    y, x, a = M.CYLINDER_Y, SHOE_X, M.DRUM_EDGE
    r = M.CYLINDER_BORE / 2
    foot = hull(rod(17, (a + 3.1, y, 0), (a + 9, y, 0), 28), *[rod(7, (a + 3.1, y - 6, z), (a + 9, y - 6, z), 16) for z in (-19, 19)])
    body = union([rod(r + 4.5, (x, y, -25), (x, y, 25), 32), foot, rod(14, (a + 6, y, 0), (x, y, 0), 28), rod(9, (a + 4, y, 0), (a - 14, y, 0), 6)])
    body = body - rod(r, (x, y, -40), (x, y, 40), 32)
    pistons = [union([rod(r - .1, (x, y, s * 9), (x, y, s * 25), 28), rod(5.5, (x, y, s * 25), (x, y, s * 32.5), 20), hull(rod(r + 6, (x, y, s * 20), (x, y, s * 24.5), 28), rod(7, (x, y, s * 30.5), (x, y, s * 31), 20)) - rod(5.4, (x, y, s * 20), (x, y, s * 40), 16)]) for s in (-1, 1)]
    bleed = union([rod(4, (a - 10, y, -14), (a - 28, y, -14), 6), rod(5.5, (a + 4, y, -14), (a - 12, y, -14), 6)])
    return union([body, *pistons, bleed])


def _two_coils(a, b, radius, wire_radius, coil_length, turns):
    """The upper shoe spring: two coils near its hooked ends with a straight wire between them, as in the maker's kit K-207."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = np.linalg.norm(b - a)
    t = np.linspace(0, turns * TAU, int(turns * 8) + 1)
    coil = lambda z0: np.c_[radius * np.cos(t), radius * np.sin(t), z0 + coil_length * t / t[-1]]
    hook = np.array([[-1.4 * radius, 0, 1.5 * radius], [0, 0, 0], [0, 0, 6]])
    path = np.vstack([hook, coil(10), [[0, 0, 14 + coil_length], [0, 0, n - 14 - coil_length]], coil(n - 10 - coil_length), hook[::-1] * [-1, 1, -1] + [0, 0, n]])
    return put(swept(path, ring_points(wire_radius, 5)), a, b - a)


def shoe_springs():
    """The upper and lower return springs and the two cups that hold the shoes against the plate, in the wheel's frame."""
    x = SHOE_X
    top = _two_coils((x + 5, M.CYLINDER_Y - 37, -62), (x + 5, M.CYLINDER_Y - 37, 62), 5.2, 1.0, 20, 5)
    low = pull_spring((x + 5, M.ANCHOR_Y + 24, -57), (x + 5, M.ANCHOR_Y + 24, 57), 4.4, .9, 60, 12)
    parts = [top, low]
    for s in (-1, 1):
        y, z = 4, s * (R - 22)
        a = np.linspace(0, 3 * TAU, 22)
        spring = swept(np.c_[np.linspace(0, 13, len(a)), y + 6 * np.cos(a), z + 6 * np.sin(a)] + [x + 2, 0, 0], ring_points(.8, 4))
        parts += [spring, rod(9, (x + 15, y, z), (x + 17, y, z), 24), rod(1.8, (M.DRUM_EDGE - 1, y, z), (x + 19, y, z), 10), rod(4, (M.DRUM_EDGE - 1, y, z), (M.DRUM_EDGE + .5, y, z), 14)]
    return union(parts)


# Outlines traced from the maker's photos, in their pixels: outer edge, holes. The first hole is the pivot.
LEVER = ([(54, 103), (59, 160), (112, 238), (163, 266), (267, 367), (373, 440), (448, 475), (515, 496), (579, 505), (705, 506), (771, 531), (804, 591), (791, 697), (808, 731), (869, 759), (900, 752), (957, 686), (1053, 556),
          (1147, 410), (1133, 369), (950, 309), (834, 258), (751, 204), (666, 123), (609, 98), (548, 92), (432, 110), (374, 108), (313, 87), (239, 35), (198, 32), (108, 44), (77, 65)],
         [[(249, 118), (272, 156), (245, 190), (194, 199), (154, 173), (153, 148), (176, 121), (210, 110)], [(431, 333), (475, 271), (511, 236), (605, 233), (629, 250), (641, 362), (618, 384), (550, 384), (474, 371), (444, 359)]])
PAWL = ([(1044, 226), (1017, 165), (960, 115), (891, 90), (805, 88), (326, 200), (303, 216), (293, 245), (263, 276), (234, 288), (125, 308), (87, 346), (91, 379), (125, 407), (226, 421), (256, 431), (289, 478),
         *[(289 + 24 * k, 478 + 8 * (k % 2)) for k in range(1, 25)], (894, 474), (919, 433), (997, 359), (1045, 273)],
        [[(778, 192), (839, 180), (899, 202), (928, 244), (912, 292), (886, 315), (845, 329), (803, 328), (763, 311), (738, 284), (730, 253), (748, 215)]])


def _plate(traced, scale, pivot, towards, x0, x1):
    """A traced plate with its pivot at (y, z), its length turned towards (y, z), between x0 and x1."""
    outer, holes = traced
    hub = np.mean(holes[0], 0)
    flat = lambda p: (np.asarray(p, float) - hub) * [scale, -scale]
    far = max(flat(outer), key=lambda p: p @ p)
    turn = np.arctan2(towards[1], towards[0]) - np.arctan2(far[1], far[0])
    c, s = np.cos(turn), np.sin(turn)
    place = lambda p: flat(p) @ np.array([[c, s], [-s, c]]) + pivot
    shape = outline(place(outer))
    for h in holes:
        shape = shape - outline(place(h))
    return shape.extrude(x1 - x0).transform(np.array([[0, 0, 1.0, x0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]]))


def adjuster():
    """The strut between the shoes, the self-adjusting lever and its toothed pawl, and the handbrake lever, in the wheel's frame."""
    x, y = SHOE_X, M.CYLINDER_Y - 21
    strut = union([box(x + 2.2, x + 4.8, y - 7, y + 7, -66, 58), box(x + 2.2, x + 7, y - 7, y - 4, -52, 40)])
    lever = _plate(LEVER, .054, PIN, (-66, 20), x + 5.0, x + 7.4)
    pawl = _plate(PAWL, .045, (47, 87), (-36, -5), x + 7.6, x + 9.8) + rod(3.6, (x + 1.7, 47, 87), (x + 11, 47, 87), 16)
    cy, cz = np.array(M.BRAKE_CABLE_IN)[1:] - AXLE[1:]
    hand = prism(outline([(86, -8), (88, 4), (76, 12), (30, 20), (cy + 12, cz - 45), (cy - 6, cz - 52), (cy - 8, cz - 62), (cy + 8, cz - 62), (30, 2), (64, -4)], 3), 0, 3).transform(np.array([[0, 0, 1.0, x - 7], [1.0, 0, 0, 0], [0, 1.0, 0, 58]]))
    pivot = rod(5.0, (x - 9, *PIN), (x + 9.4, *PIN), 18)
    return union([strut, lever, pawl, hand, pivot])


# --- Handbrake -------------------------------------------------------------------------------------------------------
def handbrake_grip():
    """A bar with a low roof and ribs all round but underneath, and the button that frees the ratchet."""
    b, (rear, front) = M.HANDBRAKE_BAR, (np.array(p, float) for p in M.HANDBRAKE_GRIP)
    way, long = front - rear, np.linalg.norm(front - rear)
    along = lambda z: (z - rear[2]) / way[2] * long
    def section(t, by):
        w, e = (float(np.interp(t, (0, long), v)) for v in (b["half"], b["eave"]))
        h, low = b["ridge"], float(np.interp(t, (long - 18, long - 11), b["low"]))
        return [(w - 4 - by, low), (w - by, low + 4), (w - by, e - .3 * by), (1.5, h - by), (-1.5, h - by), (-w + by, e - .3 * by), (-w + by, low + 4), (-w + 4 + by, low)]
    count, z0, z1 = b["ribs"]
    step = (along(z1) - along(z0)) / count
    rows = [(0, 0), *[(along(z0) + k * step + d, by) for k in range(count) for d, by in ((0, 0), (.3, 1.1), (1.2, 1.1), (1.5, 0))], (long - 11, 0), (long - 3, 0), (long, 2.2)]
    r, end = M.HANDBRAKE_BUTTON[0], along(M.HANDBRAKE_BUTTON[1]) - long + 5
    button = put(turned([(0, 0), (r, 0), (r, end - 2), (r - 2, end), (0, end)], 20), front - way / long * 5, way)
    return put(loft([(t, section(t, by)) for t, by in rows]), rear, way, (1, 0, 0)), button


def handbrake_lever():
    """Grip and button, the pressed lever that runs back inside the cover, and its ratchet on the tunnel."""
    pivot, yoke = np.array(M.HANDBRAKE_PIVOT, float), np.array(M.HANDBRAKE_YOKE)
    x, (ahead, behind), rear = pivot[0], M.HANDBRAKE_FOOT, M.HANDBRAKE_GRIP[0]
    floor = min(ahead, behind)
    ring = lambda z, a, b, w, h: [(a - w, b - h, z), (a + w, b - h, z), (a + w, b + h, z), (a - w, b + h, z)]
    lever = skin([ring(*r) for r in sorted(M.HANDBRAKE_LEVER)] + [ring(rear[2] + 4, rear[0] + .5, rear[1] - 1, 10, 6)])
    side = [(-20, 452), (-34, 461), (-86, 460), (-102, 448), (-102, 428), (-70, 420), (-30, 446)]             # two pressed cheeks round the pivot, under the cover's top
    flat = outline([(-z, y) for z, y in side], 5)
    upright = lambda depth, at: flat.extrude(depth).transform(np.array([[0, 0, 1.0, at], [0, 1, 0, 0], [-1, 0, 0, 0]]))
    cheeks = union([upright(2, x - 14), upright(2, x + 12), (flat - flat.offset(-2.2)).extrude(28).transform(np.array([[0, 0, 1.0, x - 14], [0, 1, 0, 0], [-1, 0, 0, 0]]))])
    # the arm below the floor, the ratchet and the feet on the tunnel
    arm = hull(rod(9, (x - 4, pivot[1], pivot[2]), (x + 4, pivot[1], pivot[2]), 20), rod(8, (x - 4, yoke[1] + 4, yoke[2] + 32), (x + 4, yoke[1] + 4, yoke[2] + 32), 20))
    foot = [box(x - 30, x + 30, ahead, ahead + 3, pivot[2] + 30, pivot[2] + 59), box(x - 27, x + 27, behind, behind + 3, pivot[2] - 65, pivot[2] - 37)]
    posts = [box(x + s * 17 - 1.5, x + s * 17 + 1.5, floor, pivot[1] + 14, pivot[2] - 50, pivot[2] + 40) ^ upright_plate(x + s * 17, pivot, floor) for s in (-1, 1)]
    bolts = [put(bolt(8, 14, washer=16), (x + s * 20, y + 3, z), (0, -1, 0)) for s, y, z in ((1, ahead, pivot[2] + 51), (-1, behind, pivot[2] - 56.5))]
    pin = rod(6, (x - 18.5, pivot[1], pivot[2]), (x + 18.5, pivot[1], pivot[2]), 18)
    return union([*handbrake_grip(), lever, cheeks, arm, *foot, *posts, *bolts, pin])


def upright_plate(x, pivot, floor):
    shape = outline([(-(pivot[2] + 52), floor), (-(pivot[2] - 62), floor), (-(pivot[2] - 24), pivot[1] + 12), (-(pivot[2] + 16), pivot[1] + 12)], 4)
    return shape.extrude(10).transform(np.array([[0, 0, 1.0, x - 5], [0, 1, 0, 0], [-1, 0, 0, 0]]))


def handbrake_cable():
    """Equaliser, both cables and their sheaths to the back plates."""
    yoke = np.array(M.HANDBRAKE_YOKE, float)
    r = 46.0
    arc = [yoke + [r * np.sin(q), 0, -r + r * np.cos(q)] for q in np.linspace(-np.pi / 2, np.pi / 2, 19)]
    groove = swept(smooth_path(arc, 7), [(-7, -2), (7, -2), (7, 6), (-7, 6)])
    link = hull(rod(8, yoke + [0, -5, -6], yoke + [0, 5, -6], 18), rod(8, yoke + [0, -5, 30], yoke + [0, 5, 30], 18)) - union([rod(4.5, yoke + [0, -20, 30], yoke + [0, 20, 30], 12), box(yoke[0] - 16.2, yoke[0] + 4.4, yoke[1] - 20, yoke[1] + 30, yoke[2] + 18, yoke[2] + 45)])
    parts = [groove, link, wire(arc, 1.9, 7, 8)]
    for s in (-1, 1):
        m = np.array([s, 1, 1])
        way = np.array(M.CABLE_WAY["left" if s > 0 else "right"], float)
        start = arc[-1] if s > 0 else arc[0]
        front = way[0] * m
        ahead = (front - start) / np.linalg.norm(front - start)
        parts += [wire([start, front], 1.9, 9, 8), wire(way * m, 4.4, 10, 10), rod(6.5, front - 6 * ahead, front - 46 * ahead, 14), rod(9, front - 24 * ahead, front - 18 * ahead, 6), rod(9, front - 36 * ahead, front - 30 * ahead, 6),
                  box(front[0] - 14, front[0] + 14, front[1] - 12, front[1] + 26, front[2] + 24, front[2] + 27)]
        end = way[-1] * m
        last = (way[-1] - way[-2]) * m / np.linalg.norm(way[-1] - way[-2])
        parts += [rod(7.5, end - 22 * last, end + 6 * last, 16)]
        # inside the drum the bare cable, with its spring, hooks into the lever
        inner = np.array([SHOE_X - 5, end[1] - 6, AXLE[2] + (end[2] - AXLE[2]) - 6]) * [s, 1, 1]
        parts += [rod(1.9, end, inner, 8), rod(4, inner - 4 * last, inner + 4 * last, 12)]
    return union(parts)
