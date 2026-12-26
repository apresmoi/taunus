"""The rear axle, a Dana 30.

The casting and all that turns with the pinion or the crown wheel are drawn in the axle's own frame, tilted with the
pinion: x to the driver's side, y up, z forwards along the pinion, origin on the axle's axis. Tubes, brackets and half
shafts are drawn level with the car, with the same origin; so is the cover, whose joint stands upright.
"""
from functools import lru_cache

import numpy as np
from scipy.optimize import fsolve

import measurements as M
from shapes import (around, ball_bearing, bevel_gear, bolt, both, box, cut, cylinder, eased, hexagon, hull, inset, loft, nut, outline, prism, put, rays, rod,
                    skin, splined, taper_bearing, tube, turned, union)

LEVEL = M.pinion_frame()[1].T                     # from level coordinates to the tilted ones
PX, PY = M.PINION_X, -M.HYPOID
CROSS_X = np.array([[0, 0, 1.0, 0], [1, 0, 0, 0], [0, 1.0, 0, 0]])     # z becomes x, x becomes y: for things that turn about the axle


def tilt(body):
    return body.transform(np.c_[LEVEL, np.zeros(3)])


def upright(body):
    """From the tilted frame to the level one."""
    return body.transform(np.c_[LEVEL.T, np.zeros(3)])


# --- Crown wheel and pinion ------------------------------------------------------------------------------------------
SPIRAL = np.radians(22)                           # of the crown wheel's teeth at their middle, right-handed
SLOPE = np.tan(np.radians(17.5))                  # the crown wheel's cone
MIDDLE, OUTER, INNER = 76.0, M.CROWN_D / 2, 62.5  # radii of the teeth
RATE = M.FINAL_DRIVE


def _pitch_point():
    """Where the two pitch surfaces touch, so that both teeth slide only along their length: y and the distance from the pinion."""
    def gaps(v):
        y, d, k = v
        z = np.sqrt(MIDDLE ** 2 - y ** 2)
        slide = np.array([RATE * (y - PY), -RATE * d + z, -y])
        along = np.array([SLOPE * np.cos(SPIRAL), y / MIDDLE * np.cos(SPIRAL) - z / MIDDLE * np.sin(SPIRAL), z / MIDDLE * np.cos(SPIRAL) + y / MIDDLE * np.sin(SPIRAL)])
        return slide - k * along
    return fsolve(gaps, [PY + 4, 29, 40])


PITCH_Y, PITCH_D, _ = _pitch_point()
PITCH_X = PX + PITCH_D


def _crown_tooth(extra=0.0, deeper=0.0, stations=7):
    """One tooth, about the z axis with its tip towards -z; it stands where the pinion touches it."""
    rings = []
    middle_angle = np.arctan2(np.sqrt(MIDDLE ** 2 - PITCH_Y ** 2), PITCH_Y)
    for r in np.linspace(INNER - .5 * bool(extra), OUTER + .5 * bool(extra), stations):
        depth = 9.0 * (r / OUTER) ** .8
        z = PITCH_X + (r - MIDDLE) * SLOPE
        a = middle_angle + np.tan(SPIRAL) * np.log(r / MIDDLE)
        thick = np.pi * r / M.RATIO_TEETH[1] * .98
        ring = []
        for h, side in ((-(.76 * depth + 1.5), -1), (.24 * depth + deeper, -1), (.24 * depth + deeper, 1), (-(.76 * depth + 1.5), 1)):
            t = side * ((thick - .12) / 2 + extra - h * np.tan(np.radians(20)) / np.cos(SPIRAL)) / r
            ring.append((r * np.cos(a + t), r * np.sin(a + t), z - h))
        rings.append(ring)
    return skin(rings)


@lru_cache(None)
def crown():
    """About z, back face at +CROWN_BACK. A tooth space is 0.76 of the depth below the pitch cone."""
    root = lambda r: PITCH_X + (r - MIDDLE) * SLOPE + .76 * 9.0 * (r / OUTER) ** .8 + .6
    bore = M.CROWN_BORE / 2
    body = turned([(bore, root(INNER) - 2.5), (INNER - 2.5, root(INNER) - 2.5), (INNER, root(INNER)), (OUTER, root(OUTER)), (OUTER, root(OUTER) + 5), (OUTER - 6, M.CROWN_BACK), (bore, M.CROWN_BACK)], 86)
    tooth = _crown_tooth()
    teeth = [tooth.rotate((0, 0, 360 * k / M.RATIO_TEETH[1])) for k in range(M.RATIO_TEETH[1])]
    holes = [cylinder(5, M.CROWN_BACK - 14, M.CROWN_BACK + 1, 14).translate((61.5, 0, 0)).rotate((0, 0, 360 * k / M.CROWN_BOLTS)) for k in range(M.CROWN_BOLTS)]
    return cut(union([body, *teeth]), holes)


@lru_cache(None)
def pinion():
    """Cut the way a gear cutter does it: the crown wheel's tooth rolls through the blank."""
    z0, z1 = M.PINION_FACE, M.PINION_FACE + M.PINION_HEAD
    radius = []                                                            # how far the blank may reach without touching the crown wheel
    for z in np.linspace(z0, z1, 7):
        y = np.linspace(-80, 40, 241)
        r = np.clip(np.hypot(y, z), INNER, OUTER)
        x = PITCH_X + (r - MIDDLE) * SLOPE + .76 * 9.0 * (r / OUTER) ** .8 + .6
        radius.append((min(np.hypot(x - PX, y - PY).min() - 1.0, 41.0), z))
    radius[-1] = (radius[-2][0] - 1.5, z1)
    blank = turned([(0, z0), *radius, (0, z1)], 60)
    tool = _crown_tooth(.10, .7, 6)
    turn = np.array([[0, 0, 1.0, 0], [1, 0, 0, 0], [0, 1.0, 0, 0]])
    cuts = []
    for t in np.arange(-34, 34.1, 1.7):
        here = tool.rotate((0, 0, t)).transform(turn).translate((-PX, -PY, 0))
        cuts.append(here.rotate((0, 0, t * RATE)))                          # undo the pinion's own turn, which is about -z
    gap = union(cuts).simplify(.12)
    head = blank - union(around(gap, M.RATIO_TEETH[0]))
    b0, b1 = z1, z1 + M.PINION_BEARINGS["rear"][2]
    f0 = M.NOSE_END - 48
    rb, rf = M.PINION_BEARINGS["rear"][0] / 2, M.PINION_BEARINGS["front"][0] / 2
    stem = turned([(0, z1 - 1), (24, z1 - 1), (24, b0), (rb, b0), (rb, b1 + 1), (rb - 1, b1 + 4), (rb - 1, f0 - 8), (rf, f0 - 5), (rf, f0 + 23), (12.8, f0 + 24), (0, f0 + 24)], 36)
    end = M.REAR_JOINT - 33
    return union([head.simplify(.10), stem, splined(M.PINION_SPLINES, 14.2, 12.9, f0 + 22, end), cylinder(9.8, end - 2, end + 19, 24), nut(18, end + 2.6, 34)])


def pinion_bearings(which):
    bore, outside, width = M.PINION_BEARINGS[which]
    if which == "rear":                                                    # behind the pinion's head, its small end forwards
        return taper_bearing(bore, outside, width, 17, M.PINION_FACE + M.PINION_HEAD, 1).translate((PX, PY, 0))
    return taper_bearing(bore, outside, width, 15, M.NOSE_END - 48, -1).translate((PX, PY, 0))


def pinion_seal():
    z, (bore, outside, height) = M.NOSE_END, M.PINION_SEAL
    r, o = bore / 2, outside / 2
    return turned([(r + .3, z - height + 4), (r + 2, z - height), (o, z - height), (o, z + .8), (o - 2.5, z + .8), (o - 2.5, z - height + 3), (r + 4.5, z - height + 3), (r + 2.6, z - 4), (r + .3, z - 6)], 48).translate((PX, PY, 0))


# --- Differential ----------------------------------------------------------------------------------------------------
def side_gear():
    """Around z, towards +z; the spider's axle passes through the origin."""
    spider, own = M.DIFF_TEETH
    teeth = bevel_gear(own, spider, M.DIFF_MODULE, 12.5, .5)
    body = turned([(0, 15), (17, 15), (27, 22.8), (30, 24.6), (30, 27), (21, 27), (21, 46), (0, 46)], 44)
    return (union([teeth, body]) - splined(M.HALF_SHAFT_SPLINES, M.HALF_SHAFT_SPLINE_D / 2 + .1, M.HALF_SHAFT_SPLINE_D / 2 - 1.2, 0, 60, .02))


def spider_gear():
    spider, own = M.DIFF_TEETH
    teeth = bevel_gear(spider, own, M.DIFF_MODULE, 12.5, .5).rotate((0, 0, 180 / spider))
    body = turned([(0, 21.4), (9.2, 21.4), (14.7, 32.6), (17, 34.4), (16.5, 36), (12, 38.5), (0, 39.6)], 32)
    return union([teeth, body]) - cylinder(M.CROSS_PIN_D / 2 + .1, 0, 60, 24)


def cross_pin():
    return rod(M.CROSS_PIN_D / 2, (0, -50.5, 0), (0, 50.5, 0), 28) - rod(3, (-20, 44, 0), (20, 44, 0), 12)


def diff_case():
    """About z (the axle), the flange for the crown wheel at CROWN_BACK."""
    a, b = M.CROWN_BACK, M.CROWN_BACK + 9.5
    n0, n1 = M.SIDE_BEARING_X
    rb, bore = M.SIDE_BEARING[0] / 2, M.CROWN_BORE / 2
    outer = turned([(0, -n1 - 2), (rb, -n1 - 2), (rb, -n0), (31, -n0 + .5), (36, -n0 + 6), (51, -40), (52.5, -34), (52.5, 24), (bore - .1, 26), (bore - .1, a), (72, a), (72, b - 3), (64, b), (40, n0 - 4), (31, n0 - .5), (rb, n0), (rb, n1 + 2), (0, n1 + 2)], 56)
    inner = turned([(0, -31.2), (21.3, -31.2), (30.5, -27.5), (36, -24), (43.4, -13), (43.4, 13), (36, 24), (30.5, 27.5), (21.3, 31.2), (0, 31.2)], 48)
    bore_z = union([cylinder(16.4, -200, 200, 32), cylinder(21.4, -46.5, 46.5, 36)])
    windows = box(-29, 29, -70, 70, -26, 20)
    pin = rod(M.CROSS_PIN_D / 2 + .05, (-70, 0, 0), (70, 0, 0), 28)
    holes = [cylinder(5.2, a - 1, b + 1, 14).translate((61.5, 0, 0)).rotate((0, 0, 360 * k / M.CROWN_BOLTS)) for k in range(M.CROWN_BOLTS)]
    bolts = [put(bolt(10, 22), (61.5, 0, b - 1.2), (0, 0, -1)).rotate((0, 0, 360 * k / M.CROWN_BOLTS)) for k in range(M.CROWN_BOLTS)]
    return union([cut(outer, inner, bore_z, windows, pin, holes), *bolts])


def side_bearing():
    """For the driver's side, about z, its thin end outwards."""
    return taper_bearing(*M.SIDE_BEARING, 18, M.SIDE_BEARING_X[0], 1)


# --- Casting and tubes -----------------------------------------------------------------------------------------------
def _arm_way(side=1):
    way = np.array(M.UPPER_WAY) * [side, 1, 1]
    return way / np.linalg.norm(way)


def _eye_axis(side=1):
    """Direction of the upper arm's rear bolt: level, across the arm."""
    way = _arm_way(side)
    axis = np.cross((0, 1, 0), way)
    return axis / np.linalg.norm(axis)


def _cover_bolts():
    """All ten, x and y from the axle's middle."""
    return [(s * x, y) for x, y in M.COVER_BOLTS for s in ((-1, 1) if x else (1,))] + [M.COVER_BOTTOM_BOLT]


def housing():
    """The casting in the middle with both tubes. The joint with the cover stands upright, while the pinion tilts."""
    f, wall = M.COVER_FACE, 8.0
    edge = eased(both(M.COVER_EDGE), 14, 60)
    circle = lambda r, x, y, squash=1.0: rays([(x + r * np.cos(t), y + r * squash * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 121)[:-1]], (x, y), 60)
    body = eased(both([(0, 109), (42, 108), (57, 96), (66, 74), (79, 47), (90, 0), (86, -46), (74, -84), (48, -107), (0, -112)]), 12, 60)
    belly, neck = body * .985, circle(98, 0, -7, .97)
    outer = loft([(f - 8, body), (10, body), (38, belly), (66, neck), (88, circle(81, 0, -14)), (103, circle(65, -4, -21)), (118, circle(52, PX, PY)), (134, circle(46.5, PX, PY)),
                  (M.NOSE_END - 14, circle(M.NOSE_R - 1.5, PX, PY)), (M.NOSE_END - 13, circle(M.NOSE_R, PX, PY)), (M.NOSE_END, circle(M.NOSE_R, PX, PY))])
    inner = loft([(f - 9, inset(body, wall)), (10, inset(body, wall)), (38, inset(belly, wall)), (64, inset(neck, wall, (0, -7))), (84, circle(71, 0, -14)), (90, circle(56, -4, -21)),
                  (M.PINION_FACE + M.PINION_HEAD - 1, circle(44, PX, PY))])
    solid_parts, saddles, tools, bearings = [outer], [], [], []
    for s in (-1, 1):
        ax = lambda a, b, r, n=44: rod(r, (s * a, 0, 0), (s * b, 0, 0), n)
        solid_parts += [ax(60, 176, 40.5), ax(176, 182, 37)]                        # collars the tubes are pressed into
        # webs from the nose and from the bottom of the casting out to the collars
        across = np.array([[1.0, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]])           # drawn in (x, z)
        solid_parts.append(prism(outline([(PX + s * 30, 200), (PX + s * 41, 200), (s * 92, 74), (s * 172, 30), (s * 172, 4), (s * 40, 4)], 5), -2, 12).transform(across))
        solid_parts.append(prism(outline([(s * 176, -30), (s * 172, -44), (s * 74, -106), (s * 30, -108), (s * 40, -20), (s * 176, -4)], 5), f - 8, f + 22))
        # the eye for the upper arm
        c, n = LEVEL @ (np.array(M.EAR) * [s, 1, 1]), LEVEL @ _eye_axis(s)
        drop = np.array([0, 66.0, 0])
        solid_parts.append(hull(rod(26, c - 18 * n, c + 18 * n, 36), rod(22, c - drop - 18 * n, c - drop + 18 * n, 28)))
        tools += [rod(20.05, c - 30 * n, c + 30 * n, 40), ax(40, 185, M.TUBE_R - M.TUBE_WALL, 40), ax(M.SIDE_BEARING_X[0] - 18, M.SIDE_BEARING_X[1], M.SIDE_BEARING[1] / 2 + .05, 56)]
        # saddle and cap of the side bearing, with the cap's bolts; they reach into the cover
        saddles += [ax(M.SIDE_BEARING_X[0] + .5, M.SIDE_BEARING_X[1] + 6, 48, 48), *[rod(8, (s * 69, y, -34), (s * 69, y, -47), 6) for y in (-43, 43)]]
        bearings += [ax(M.SIDE_BEARING_X[0] - 18, M.SIDE_BEARING_X[1], M.SIDE_BEARING[1] / 2 + .05, 56), ax(40, 185, M.TUBE_R - M.TUBE_WALL, 40)]
    solid_parts += [hull(box(PX - 4, PX + 4, 60, 84, 40, 46), box(PX - 4, PX + 4, 6, 14, 150, 210)), hull(box(PX - 4, PX + 4, -112, -80, 30, 36), box(PX - 4, PX + 4, -78, -66, 150, 210))]
    # seats of the pinion's bearings, and room for the crown wheel and the pinion's head
    rb, rf = M.PINION_BEARINGS["rear"][1] / 2, M.PINION_BEARINGS["front"][1] / 2
    b0 = M.PINION_FACE + M.PINION_HEAD
    f0, f1 = M.NOSE_END - 48, M.NOSE_END - 48 + M.PINION_BEARINGS["front"][2]
    seats = turned([(0, b0 - 30), (rb + .05, b0 - 30), (rb + .05, b0 + 25.4), (28, b0 + 25.5), (30, b0 + 40), (30, f0 - 12), (26, f0 - .1), (rf + .05, f0), (rf + .05, f1 + 6), (M.PINION_SEAL[1] / 2 + .05, f1 + 7), (M.PINION_SEAL[1] / 2 + .05, M.NOSE_END + 1), (0, M.NOSE_END + 1)], 48).translate((PX, PY, 0))
    crown_room = rod(M.CROWN_D / 2 + 3, (PITCH_X - 12, 0, 0), (M.CROWN_BACK + 12, 0, 0), 72)
    head_room = cylinder(43, 40, b0 + .3, 48).translate((PX, PY, 0))
    casting = upright(cut(union(solid_parts) - inner, tools, seats, crown_room, head_room))
    flange = prism(edge, f, f + 12) - loft([(f - 1, inset(edge, 24)), (f + 13, inset(edge, 24))])
    holes = [cylinder(4.6, f - 1, f + 20, 14).translate((x, y, 0)) for x, y in _cover_bolts()]
    return union([cut(union([casting, flange]), box(-200, 200, -200, 200, f - 100, f), holes), upright(cut(union(saddles), bearings, crown_room)), tubes()])


def tubes():
    """Both axle tubes with everything welded to them. Level frame."""
    parts = []
    y0 = np.array(M.AXLE_AT)
    arm = np.array(M.LOWER_REAR) - y0
    stud = np.array(M.SHOCK_LOW) - y0
    r, inside = M.TUBE_R, M.TUBE_R - M.TUBE_WALL
    x0, x1, half = M.TUBE_FLANGE
    turn = np.array([[0, 0, 1.0, 0], [1, 0, 0, 0], [0, 1.0, 0, 0]])                  # z becomes x; x, y become y, z
    for s in (-1, 1):
        profile = [(inside, 150), (r, 150), *[(q, x) for x, q in M.TUBE_END], (44, x1), (M.WHEEL_BEARING[1] / 2 + .05, x1), (M.WHEEL_BEARING[1] / 2 + .05, x1 - M.WHEEL_BEARING[2] - 1), (inside, x1 - M.WHEEL_BEARING[2] - 6)]
        flange = prism(outline([(half, -46), (half - 6, -72), (-half + 6, -72), (-half, -46), (-half, 46), (-half + 6, 72), (half - 6, 72), (half, 46)], 9), x0, x1)
        flange = flange - cylinder(M.WHEEL_BEARING[1] / 2 + .05, x0 - 5, x1 + 5, 48) - union([cylinder(5.2, x0 - 5, x1 + 5, 14).translate((a, b, 0)) for a in (-29, 29) for b in (-57, 57)])
        one = union([turned(profile, 48), flange]).transform(turn)
        # plates that hold the lower arm
        w = M.LOWER_WIDTH / 2
        side = outline([(-31, 20), (31, 20), (33, -40), (30, arm[1] - 22), (14, arm[1] - 36), (-14, arm[1] - 36), (-30, arm[1] - 22), (-33, -40)], 6)
        for x in (arm[0] - w - 6.5, arm[0] + w + 2.5):
            plate = prism(side, 0, 4).transform(np.array([[0, 0, 1.0, x], [0, 1, 0, 0], [-1.0, 0, 0, arm[2]]]))
            one += plate - rod(inside + 2, (0, 0, 0), (700, 0, 0), 40) - rod(6.3, (x - 5, arm[1], arm[2]), (x + 9, arm[1], arm[2]), 16)
        # the box behind it that carries the shock absorber
        a, b = arm[0] + w + 3, 540.0
        tower = union([box(a - 40, b, stud[1] - 31, 12, -58, -54) ^ prism(outline([(a - 38, 12), (a - 38, -20), (a - 26, stud[1] - 12), (a - 14, stud[1] - 31), (b, stud[1] - 31), (b, 12)], 4), -80, -40),
                       box(b - 4, b, stud[1] - 31, 6, -56, -22), box(a + 1, a + 5, stud[1] - 31, 6, -56, -22), box(a + 1, b, stud[1] - 31, stud[1] - 27, -56, -30)])
        one += tower - rod(inside + 2, (0, 0, 0), (700, 0, 0), 40)
        one += union([rod(9, (stud[0], stud[1], -55), (stud[0], stud[1], stud[2] + M.SHOCK_EYES[0][1] / 2 + .1), 20), rod(M.SHOCK_EYES[0][0] / 2, (stud[0], stud[1], -60), (stud[0], stud[1], stud[2] - M.SHOCK_EYES[0][1] / 2), 20), rod(6, (stud[0], stud[1], -60), (stud[0], stud[1], M.SHOCK_STUD_END - y0[2]), 18)])
        # saddle under the bump rubber
        bx = M.BUMP_AT[0] - y0[0]
        top = M.SADDLE_Y - y0[1]
        one += union([box(bx - 36, bx + 36, top - 4, top, -34, 34), box(bx - 36, bx - 32, 4, top, -31, 31), box(bx + 32, bx + 36, 4, top, -31, 31)]) - rod(inside + 2, (0, 0, 0), (700, 0, 0), 40)
        parts.append(one if s > 0 else one.mirror((1, 0, 0)))
    parts.append(rod(5, (330, 30, 0), (330, 47, 0), 16) + rod(7.5, (330, 44, 0), (330, 54, 0), 16))    # breather, c131
    return union(parts)


def cover():
    """Pressed cover with its ten bolts and the filler plug, in the level frame."""
    f, t = M.COVER_FACE, 2.8
    edge = eased(both(M.COVER_EDGE), 14, 60)
    lip = prism(edge, f - t, f)
    at = lambda points, z: loft([(z - .5, points), (z + .5, points)])
    z, cx, cy, half, high = M.COVER_DOME
    oval = lambda x, y, a, b: np.array([(x + a * np.cos(q), y + b * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 33)[:-1]])

    def pressed(by):
        """The hollow shape behind the flange; `by` further in for its inside."""
        dome = hull(at(inset(edge, 23 + by), f - .5), at(inset(edge, 28 + by), f - 12 + by), at(oval(cx, cy, half - by, high - by), z + .5 + by), at(oval(40, cy, 30 - by, high - by), z + .5 + by))
        first, *_, last = M.COVER_DRUM
        drum = turned([(0, first[0] + by), (first[1] - by - 4, first[0] + by), *[(r - by, x + (4 if i == 0 else 0)) for i, (x, r) in enumerate(M.COVER_DRUM)], (0, last[0])], 72).transform(CROSS_X)
        return dome + (drum ^ box(-200, 200, -200, 200, -200, f))
    x, y = M.FILLER
    outside, inside = pressed(0), pressed(t) + at(inset(edge, 23 + t), f + 1) + at(inset(edge, 23 + t), f - 1)
    plug = union([rod(17, (x, y, z + 5), (x, y, z - 5), 28), put(hexagon(24, 0, 7), (x, y, z - 4), (0, 0, -1))])
    places = _cover_bolts()
    holes = [cylinder(4.6, f - 10, f + 1, 14).translate((a, b, 0)) for a, b in places]
    bolts = [put(bolt(8, 20, 13.5, washer=17), (a, b, f - t), (0, 0, 1)) for a, b in places]
    shell = union([lip - prism(inset(edge, 23 + t), f - 10, f + 1), outside - inside])
    return union([cut(shell, holes, rod(16.5, (x, y, z + 20), (x, y, z - 30), 28)), plug, *bolts])


# --- Half shafts -----------------------------------------------------------------------------------------------------
def half_shaft():
    """About z, for the driver's side: z runs outwards from the car's middle."""
    r, x1 = M.HALF_SHAFT_D / 2, M.TUBE_FLANGE[1]
    rb, face = M.WHEEL_BEARING[0] / 2, M.HUB_FACE
    rs = M.HALF_SHAFT_SPLINE_D / 2
    body = turned([(0, 66), (rs - .2, 66), (r - 1, 80), (r, 100), (r, x1 - 52), (rb, x1 - 48), (rb, x1 + 3), (rb + 3.5, x1 + 4), (rb + 3.5, x1 + 18), (28, face - 14), (30, face - 11), (M.HUB_D / 2 - 1, face - 10), (M.HUB_D / 2, face - 9), (M.HUB_D / 2, face - 1),
                   (M.HUB_D / 2 - 1, face), (M.DRUM_BORE / 2 - .1, face), (M.DRUM_BORE / 2 - .1, face + 9), (M.DRUM_BORE / 2 - 2, face + 11), (22, face + 11), (18, face + 3), (0, face + 3)], 44)
    collar = tube(rb + 8, rb - .1, x1 - M.WHEEL_BEARING[2] - 15.2, x1 - M.WHEEL_BEARING[2] - 1.2, 40)       # lock ring, pressed on behind the bearing
    splines = splined(M.HALF_SHAFT_SPLINES, rs, rs - 1.3, 19, 68)
    hole = cylinder(11, face - 20, face + 1, 24).translate((41, 0, 0)).rotate((0, 0, 45))      # the socket reaches the bearing's nuts through it
    studs = []
    for k in range(M.STUDS):
        studs.append(union([cylinder(M.STUD_D / 2, face - 3, face + 34, 18), cylinder(9.5, face - 13.5, face - 9.5, 20)]).translate((M.STUD_CIRCLE / 2, 0, 0)).rotate((0, 0, 90 * k)))
    return union([body - hole, collar, splines, *studs])


def wheel_bearing():
    """Sealed bearing with the plate and the four bolts that hold it in the tube, about z."""
    bore, outside, width = M.WHEEL_BEARING
    x0, x1, half = M.TUBE_FLANGE
    bearing = ball_bearing(bore, outside, width, 9, x1 - width - .5, sealed=True)
    half -= 3
    plate = prism(outline([(half, -42), (half - 8, -68), (-half + 8, -68), (-half, -42), (-half, 42), (-half + 8, 68), (half - 8, 68), (half, 42)], 9), x1 + 2.6, x1 + 6.4)
    plate = plate - cylinder(outside / 2 - 8, x1, x1 + 10, 40) + tube(outside / 2 - 1, outside / 2 - 8, x1 - .5, x1 + 6.4, 44)
    bolts = []
    for a in (-29, 29):
        for b in (-57, 57):
            bolts.append(union([put(bolt(10, 24, washer=0), (0, 0, x0), (0, 0, 1)), nut(10, x1 + 8, 19)]).translate((a, b, 0)))
    return union([plate - union([cylinder(5.1, x1, x1 + 10, 14).translate((a, b, 0)) for a in (-29, 29) for b in (-57, 57)]), bearing, *bolts])
