"""Battery with clamps and cables, starter, alternator with bracket, voltage regulator."""
import numpy as np

import measurements as M
from part import Part
from shapes import arc, bevel, box, cone, cut, group, hex_bolt, hex_head, hex_nut, hull, join, polygon, prism, put, rod, round_off, rounded, tube, turned

UP = (0, 1, 0)


# --- Battery -----------------------------------------------------------------------------------------------------------
def battery():
    B = M.BATTERY
    (x0, x1), (z0, z1), (y0, rim) = B["x"], B["z"], B["y"]
    flat = lambda pts, lo, hi: put(prism([(x, -z) for x, z in pts], lo, hi), (0, 0, 0), UP, (1, 0, 0))
    side, rear, front = B["case"]
    case = flat(rounded(x0 + side, x1 - side, z0 + rear, z1 - front, 5), y0, rim - 23)
    lip = flat(rounded(x0, x1, z0, z1, 7), rim - 24, rim)
    lid = flat(rounded(x0 + 16, x1 - 17, z0 + 4, z1 - 4, 5), rim, B["lid"] - 3)
    pocket = box(-388, x1 + 5, B["lid"] - 21, B["lid"] + 5, z0 - 5, z0 + 57)
    pocket2 = box(-388, x1 + 5, B["lid"] - 21, B["lid"] + 5, z1 - 57, z1 + 5)
    foot = flat([(x0, z0 + 9), (x1, z0 + 9), (x1, z1 - 12), (x0, z1 - 12)], y0, y0 + 12)
    posts = [cone(9.6, 8.7, (x, B["lid"] - 26, z), (x, y, z)) for x, y, z in B["posts"]]
    eye = rod(10, (-364, B["lid"] - 4, 1575), (-364, B["lid"] - 1.5, 1575))
    ribs = [box(x0 + 20, -389, B["lid"] - 3.5, B["lid"] - .5, z0 + 6, z0 + 84), box(x0 + 20, -389, B["lid"] - 3.5, B["lid"] - .5, z0 + 90, z1 - 6)]
    return [leaning(join(cut(join(case, lip, lid), pocket, pocket2), foot, eye, ribs)), group(posts)]


def leaning(shape):
    """Turned about the middle of the battery's rim."""
    B = M.BATTERY
    middle, (a, b) = np.array([sum(B["x"]) / 2, B["y"][1], sum(B["z"]) / 2]), B["lean"]
    return put(put(shape, -middle), middle, (0, -b, 1), (1, -a, 0))


def handle():
    """A flat strap that lies in the lid, with a pivot at each end."""
    y = M.BATTERY["lid"]
    (x0, x1), z = M.BATTERY["handle_x"], M.BATTERY["handle_z"]
    strap = put(prism([(x, -z_) for x, z_ in M.BATTERY["handle"]], y - 5, y + 1), (0, 0, 0), UP, (1, 0, 0))
    return leaning(join(strap, rod(7, (x1 - 9, y - 6.5, z), (x1, y - 6.5, z)), rod(7, (x0, y - 6.5, z), (x0 + 9, y - 6.5, z))))


def flap(which):
    """Terminal cover, plus (0) or minus (1): a face on a hinge, with a band along the far edge and round the corner towards the engine."""
    B = M.BATTERY["flap"]
    hinge, end, far = (np.array(p, float) for p in M.BATTERY["flaps"][which])
    wide, deep, r, t = np.linalg.norm(end - hinge), B["deep"], B["corner"], 1.5
    x = (end - hinge) / wide
    y = far - hinge - ((far - hinge) @ x) * x
    high = np.linalg.norm(y)
    s = 1 if which else -1                                       # the side of the face on which the band stands
    span = lambda z0, z1: sorted((s * z0, s * z1))
    edge = lambda i, x0, y0: [(x0, y0), (wide - i, y0), (wide - i, high - r), *arc((wide - r, high - r), r - i, 0, 90, 8)[1:], (x0, high - i)]
    shell = cut(prism(edge(0, 0, 0), *span(0, deep)), prism(edge(t, -1, -1), *span(t, deep + 1)))
    holes = [box(k, k + 3.4, high - 4, high + 1, *span(4.5, 6.5)) for k in np.arange(4.5, wide - r, 5.7)]
    holes += [box(-1.7, 1.7, r - 4, r + 1, *span(4.5, 6.5)).rotate((0, 0, 0), (0, 0, 1), -k).translate((wide - r, high - r, 0)) for k in np.arange(6, 90, 13)]
    u, v = B["slot"]
    holes += [box(u - 1.7, u + 1.7, v - 6.6, v + 6.6, -3, 3)] + ([] if which else [box(u - 7.2, u + 7.2, v - 1, v + 1, -3, 3)])
    strip = box(0, wide, -2, -.5, *((-B["hinge"], 0) if which else (0, B["hinge"])))
    return [put(cut(shell, *holes), hinge, np.cross(x, y / high), x), put(strip, hinge, (0, 0, 1), x)]


def clamp(which):
    """Brass clamp round a post: two ears with a bolt on one side, a stud for the cables on the other. The plus one has a wing nut, the minus one a bolt."""
    x, y, z = M.BATTERY["posts"][which]
    turned_ = lambda *points: put(prism(points, -1.5, 1.5), (25.7, 0, 0), (0, -1, 0), (1, 0, 0))
    ring = cut(rod(12.8, (0, 0, -11.4), (0, 0, -1.4)), rod(9.3, (0, 0, -12), (0, 0, 0)), box(-14, 0, -1.5, 3.5, -12, 0))
    ears = [box(-24, -7.5, lo, lo + 6.7, -11.4, -1.4).cut(rod(9.3, (0, 0, -12), (0, 0, 0))) for lo in (-8.2, 3.5)]
    screw = [rod(2.9, (-18, -12, -5.6), (-18, 21.8, -5.6)), put(prism(polygon(6, 10), 0, 6.2), (-18, 10.3, -5.6), (0, 1, 0)), put(prism(polygon(6, 10), 0, 4.5), (-18, -8.3, -5.6), (0, -1, 0))]
    plates = [box(9.5, 22, -5.5, 5.5, -11.4, -6.5), prism(polygon(18, 20.5), -11.4, -7.4).translate((25.7, 0, 0)), rod(8.8, (25.7, 0, -7.4), (25.7, 0, -4.2)), rod(7.4, (25.7, 0, -4.2), (25.7, 0, -2.9))]
    if which == 0:
        nut = join(rod(4, (25.7, 0, -4), (25.7, 0, 10.7)), cone(6.6, 5, (25.7, 0, -2.9), (25.7, 0, 4.2)),
                   turned_((-3.5, -1), (3.5, -1), (5, 3), (12.4, 14), (9.4, 16.2), (3, 7.5), (-3, 7.5), (-9.6, 14.6), (-13, 11.6), (-5, 3)))
    else:
        nut = prism(polygon(6, 13), -2.9, 2.6).translate((25.7, 0, 0))
    down = M.BATTERY["minus_low"] if which else 0
    return [put(part, (x, y - down, z), UP, (0, 0, 1) if which else (1, 0, 0)) for part in (join(ring, *ears, *plates), group(screw), nut)]


def positive_cable():
    B = M.BATTERY
    lump = round_off(box(-342, -319, 762, 782, 1425, 1452), 4)
    end = np.array(M.POSITIVE_CABLE[-1], float)
    stud = M.to_car([(M.STARTER["solenoid"][0] + 9, M.STARTER["solenoid"][1] + 14, M.STARTER["solenoid_z"][1] + 9)])[0]
    path = [*M.POSITIVE_CABLE[:-1], stud + [-14, 10, 4]]
    lug = tube([path[-1], stud], 4.2, sides=8)
    return [tube(path, M.CABLE_R["positive"], sides=10), lug, lump, tube([(-330, 772, 1447), (-337, 768, 1463)], 5, sides=8)]


def negative_cable():
    bolt = M.to_car([M.EARTH_BOLT])[0]
    path = [*M.NEGATIVE_CABLE[:-1], M.to_car([(M.EARTH_BOLT[0] - 8, M.EARTH_BOLT[1] - 2, M.EARTH_BOLT[2] - 34)])[0]]
    lug = M.to_car([(M.EARTH_BOLT[0] - 6, M.EARTH_BOLT[1] - 1, M.EARTH_BOLT[2] - 16)])[0]
    turn = M.AXES
    eye = put(join(rod(9, (0, 0, 0), (0, 0, 2.5)), box(-26, 0, -6, 6, 0, 2.5)), bolt, -turn[0], turn[2])
    return [tube(path, M.CABLE_R["negative"], sides=10), tube([path[-1], lug], 5.2, sides=8), eye, put(hex_bolt(10, 20, 17), bolt - 2.5 * turn[0], -turn[0]),
            tube([(-363, 762, 1664), (-371, 762, 1682)], 6.5, sides=8)]


# --- Alternator ----------------------------------------------------------------------------------------------------------
A = M.ALTERNATOR
ax, ay = A["at"]
bx, by = A["bolt"]
_ear = (bx - ax, by - ay)
_adjust = (M.ALTERNATOR_ADJUST[0] - ax, M.ALTERNATOR_ADJUST[1] - ay)


def _windows(z0, z1, r0, r1, n, wide, start=0):
    return [prism(arc((0, 0), r1, a - wide / 2, a + wide / 2, 4) + arc((0, 0), r0, a + wide / 2, a - wide / 2, 4), z0, z1) for a in start + np.arange(n) * 360 / n]


def alternator_housings():
    """Front and rear end frame; the stator is a part of its own. Origin on the shaft."""
    R, (s0, s1), front, rear = A["stator_r"], A["seams"], A["front"], A["rear"]
    ff = [(22, s1), (R + 1.5, s1), (R + 1.5, front - 18), (A["lip_r"], front - 12), (A["lip_r"], front - 7), (30, front - 5), (26, front), (16, front), (16, front - 9), (22, front - 11)]
    fore = cut(turned(ff), rod(R - 4, (0, 0, s1 - 1), (0, 0, front - 16)), *_windows(front - 17, front + 1, 30, R - 8, 6, 38, 10))
    aft = cut(turned([(8, rear), (44, rear), (R - 4, rear + 5), (R + 1.5, rear + 14), (R + 1.5, s0), (20, s0), (20, rear + 12), (8, rear + 12)]), rod(R - 4, (0, 0, rear + 6), (0, 0, s0 + 1)), *_windows(rear - 1, rear + 10, 34, R - 10, 8, 26, 5))
    lug = lambda at, r, z0, z1: prism(hull([(*at, r), (at[0] * .62, at[1] * .62, r * 1.5)]), z0, z1)
    fore = join(fore, cut(lug(_ear, 15, *A["ears"][1]), rod(R - 1, (0, 0, front - 30), (0, 0, front))), cut(lug(_adjust, 11, front - 16, front - 4), rod(R - 1, (0, 0, front - 30), (0, 0, front))))
    aft = join(aft, cut(lug(_ear, 14, *A["ears"][0]), rod(R - 1, (0, 0, rear - 1), (0, 0, s0))))
    holes = [rod(5.4, (*_ear, rear - 5), (*_ear, front + 5)), rod(4.6, (*_adjust, front - 30), (*_adjust, front + 5))]
    terminals = [rod(4, (28, 26, rear - 16), (28, 26, rear + 4)), rod(3, (-30, 22, rear - 12), (-30, 22, rear + 4)), rod(3, (-34, 6, rear - 12), (-34, 6, rear + 4)),
                 put(hex_nut(6, 10), (28, 26, rear - 7), (0, 0, 1)), put(prism(polygon(6, 8), 0, 4), (-30, 22, rear - 5)), put(prism(polygon(6, 8), 0, 4), (-34, 6, rear - 5))]
    screws = [rod(2.6, ((R + 4.5) * np.cos(a), (R + 4.5) * np.sin(a), rear + 12), ((R + 4.5) * np.cos(a), (R + 4.5) * np.sin(a), front - 10)) for a in np.radians((100, 215, 335))]
    return [cut(fore, *holes), cut(aft, *holes), group(terminals), group(screws)]


def alternator_stator():
    (s0, s1), R = A["seams"], A["stator_r"]
    core = cut(rod(R, (0, 0, s0), (0, 0, s1)), rod(R - 13, (0, 0, s0 - 1), (0, 0, s1 + 1)))
    winding = [cut(turned([(R - 14, z), (R - 5, z), (R - 5, z + 11), (R - 14, z + 11)]), rod(1, (0, 0, 0), (0, 0, 1))) for z in (s0 - 11, s1)]
    return [core, group(winding)]


def alternator_rotor():
    s0, s1 = A["seams"]
    poles = [prism([(20, -7), (47, -9), (47.5, 9), (20, 7)], *z) .rotate((0, 0, 0), (0, 0, 1), k * 60 + t) for z, t in (((s0 - 2, s1 - 3), 0), ((s0 + 3, s1 + 2), 30)) for k in range(6)]
    return join(rod(8.5, (0, 0, A["rear"] + 3), (0, 0, A["front"] + 44)), rod(30, (0, 0, s0 - 6), (0, 0, s1 + 6)), rod(14, (0, 0, A["rear"] + 14), (0, 0, s0 - 10)), poles)


def alternator_fan():
    z = A["front"] + 2
    disc = cut(turned([(9, z), (52, z), (66, z + 1), (66, z + 2.6), (52, z + 1.8), (9, z + 1.8)]), *_windows(z - 1, z + 4, 22, 40, 6, 24))
    vanes = [box(34, 66, -1, 1, z - 0, z + 16).rotate((50, 0, 0), (50, 0, 1), 24).rotate((0, 0, 0), (0, 0, 1), a) for a in (0, 33, 71, 104, 139, 180, 214, 250, 287, 322)]
    return join(disc, vanes)


def alternator_pulley():
    from belts import groove
    r, z = A["pulley_r"], M.PLANE_FAN[2]
    z0 = A["front"] + 4.2
    wheel = turned([(9, z0), (20, z0), (22, z - 12), (r - 1, z - 9), (r, z - 8), *groove(z, r, M.BELT_FAN), (r, z + 8), (r - 1, z + 9), (20, z + 9), (17, z + 6), (9, z + 6)])
    return [wheel, put(hex_nut(14, 22, stud=5), (0, 0, z + 6))]


def alternator_bolt():
    head, nut, end = A["bolt_z"]
    return [put(hex_bolt(10, head - end - 5, 17), (bx, by, A["ears"][1][1])), put(hex_nut(10, 17), (bx, by, A["ears"][0][0]), (0, 0, -1)), put(hex_bolt(8, 26, 13), (*M.ALTERNATOR_ADJUST, A["front"] - 4 + 5))]


def alternator_bracket():
    """Cast arm on the block that holds the alternator's lower bolt between its two ears."""
    B = M.ALTERNATOR_BRACKET
    (fx, fy), (f0, f1), under = B["foot"], B["foot_z"], B["under"]
    z0, z1 = A["ears"][0][1] + .5, under[-1][0]
    plan = put(prism([(x, -z) for x, z in B["plan"]], fy - 160, fy + 100), (0, 0, 0), (0, 1, 0), (1, 0, 0))      # seen from above
    arm = prism(hull([(bx, by, 12.7), (fx - 11, fy - 30, 13)]), f0, z1)
    rib = prism(hull([(bx + 8, by + 10, 12), (fx - 4, fy + 24, 12)]), f0 + 10, z1 - 28)
    low = put(prism([(z, -y) for z, y in under] + [(under[-1][0], -2), (under[0][0], -2)], *B["body"]), (0, 0, 0), (1, 0, 0), (0, 0, 1))
    foot = box(fx - 14, fx, fy - 50, fy + 42, f0, f1)
    bolts = [put(hex_bolt(10, 30, 16), (fx - 14, fy + y, z), (-1, 0, 0)) for y, z in ((30, f0 + 13), (30, f1 - 13), (-38, f0 + 13))]
    return [cut(round_off(join(arm, rib, low, foot).intersect(plan), 3), rod(5.4, (bx, by, z0 - 60), (bx, by, z1 + 1)), rod(A["lip_r"] + 1.5, (ax, ay, 150), (ax, ay, 300))), group(bolts)]


def alternator_strap():
    """Slotted strap that sets the belt's tension."""
    x, y = M.ALTERNATOR_ADJUST
    z = A["front"] - 4
    reach = np.hypot(x - bx, y - by)                             # it turns about the lower bolt
    outline = arc((bx, by), reach + 11, 52, 104, 12) + arc((bx, by), reach - 11, 104, 52, 12)
    slot = arc((bx, by), reach + 4.4, 74, 100, 8) + arc((bx, by), reach - 4.4, 100, 74, 8)
    return cut(prism(outline, z, z + 5), prism(slot, z - 1, z + 6))


# --- Starter ----------------------------------------------------------------------------------------------------------------
T = M.STARTER
STARTER_BOLTS = ((-46, 22), (10, -52), (-48, -36))                # [g] outside the ring gear
_s = (T["solenoid"][0] - T["at"][0], T["solenoid"][1] - T["at"][1])


def starter_body():
    r, front, flange = T["body_r"], T["front"], T["flange"]
    field = cut(rod(r, (0, 0, flange + 62), (0, 0, front - 12)), rod(r - 5, (0, 0, flange + 61), (0, 0, front - 12)))
    cover = bevel(rod(r + 1.5, (0, 0, front - 12), (0, 0, front)), 3, ">Z")
    cap = join(rod(13, (0, 0, front - 1), (0, 0, front + 6)), [put(hex_head(8, 5), (30 * np.cos(a), 30 * np.sin(a), front)) for a in np.radians((10, 190))])
    poles = [put(rod(5, (0, 0, 0), (0, 0, 1.5)), ((r - .5) * np.cos(a), (r - .5) * np.sin(a), (front + flange) / 2 + 24), (np.cos(a), np.sin(a), 0)) for a in np.radians((-20, 70, 160, 250))]
    band = cut(rod(r + 1.2, (0, 0, front - 38), (0, 0, front - 14)), rod(r - 1, (0, 0, front - 39), (0, 0, front - 13)))
    return join(field, cover, cap, poles, band)


def starter_nose():
    """Drive end: flange on the engine's rear plate, with the open nose round the pinion behind it."""
    r, z = T["body_r"], T["flange"]
    plate = prism(hull([(0, 0, r - 6), *[(x, y, 11) for x, y in STARTER_BOLTS]]), z, z + 10)
    drum = turned([(10, z + 8), (r - 4, z + 8), (r - 4, z + 18), (r + 1, z + 23), (r + 1, z + 62), (r - 5, z + 62), (r - 5, z + 25), (r - 8, z + 22), (r - 8, z + 12), (10, z + 12)])      # narrow beside the block's flange
    nose = turned([(9, T["nose"]), (15, T["nose"]), (20, T["nose"] + 6), (31, z - 14), (33, z + 1), (28, z + 1), (26, z - 12), (15, T["nose"] + 12), (9, T["nose"] + 12)])
    to_crank = np.degrees(np.arctan2(-T["at"][1], -T["at"][0]))
    nose = cut(nose, prism([(5, -60), (60, -60), (60, 60), (5, 60)], T["nose"] + 13, z - 1).rotate((0, 0, 0), (0, 0, 1), to_crank))
    lever = cut(prism(hull([(0, 0, 20), (*_s, 24)]), z + 24, T["solenoid_z"][0]), rod(r - 5, (0, 0, z + 12), (0, 0, z + 90)), rod(18.2, (*_s, T["solenoid_z"][0] - 12.2), (*_s, T["solenoid_z"][0] + 1)))
    holes = [rod(5.4, (x, y, z - 1), (x, y, z + 11)) for x, y in STARTER_BOLTS] + [rod(26, (0, 0, z - 1), (0, 0, z + 13)), rod(6.4, (0, 0, T["nose"] - 1), (0, 0, T["nose"] + 14))]
    return cut(join(plate, drum, nose, lever), *holes)


def starter_drive():
    """Pinion with its one-way clutch and spring, at rest."""
    z, n, r = T["flange"] + 6.3, T["pinion_teeth"], T["pinion_r"]   # drawn back, 3 mm clear of the ring gear
    teeth = []
    for k in range(n):
        for f, q in ((-.33, r - 3), (-.16, r + 1.9), (.16, r + 1.9), (.33, r - 3)):
            a = 2 * np.pi * (k + f) / n
            teeth.append((q * np.cos(a), q * np.sin(a)))
    pinion = prism(teeth, z - 30, z - 10)
    clutch = bevel(rod(23, (0, 0, z - 10), (0, 0, z + 10)), 1.5)
    sleeve = join(rod(11, (0, 0, z + 9), (0, 0, z + 44)), rod(20, (0, 0, z + 32), (0, 0, z + 35)))
    spring = tube([(13.5 * np.cos(a), 13.5 * np.sin(a), z + 11 + 20 * a / (2 * np.pi * 4)) for a in np.linspace(0, 8 * np.pi, 49)], 1.3, sides=6, bend=24)
    return [cut(join(pinion, clutch, sleeve), rod(6.6, (0, 0, z - 40), (0, 0, z + 50))), spring]


def starter_armature():
    z = T["flange"]
    core = rod(27, (0, 0, z + 72), (0, 0, z + 132))
    slots = [box(24, 29, -1.1, 1.1, z + 71, z + 133).rotate((0, 0, 0), (0, 0, 1), a) for a in np.arange(0, 360, 24)]
    return join(rod(6.2, (0, 0, T["nose"] + 1), (0, 0, T["front"] - 1)), cut(core, *slots), rod(20, (0, 0, z + 64), (0, 0, z + 72)), rod(17, (0, 0, z + 138), (0, 0, z + 158)))


def solenoid():
    x, y = _s
    z0, z1 = T["solenoid_z"]
    can = turned([(8, z0 - 12), (18, z0 - 12), (18, z0), (T["solenoid_r"], z0), (T["solenoid_r"], z1 - 22), (8, z1 - 22)])
    return put(can, (x, y, 0))


def solenoid_cap():
    """Black cap with the two big copper studs and the small terminal."""
    x, y = _s
    z = T["solenoid_z"][1] - 22
    base = bevel(turned([(0, z), (T["solenoid_r"] + .5, z), (T["solenoid_r"] + .5, z + 5), (T["solenoid_r"] - 3, z + 8), (T["solenoid_r"] - 5, z + 22), (0, z + 22)]), 1, ">Z")
    towers = [prism(hull([(0, s * 14, 11), (0, s * 6, 9)]), z + 20, z + 27) for s in (-1, 1)]
    return put(join(base, towers), (x, y, 0), (0, 0, 1), (.8, .6, 0))


def solenoid_studs():
    x, y = _s
    z = T["solenoid_z"][1] + 5
    studs = [put(join(rod(4, (0, 0, -2), (0, 0, 17)), prism(polygon(6, 13), .5, 6), prism(polygon(6, 13, 15), 8.5, 14)), (0, s * 14, z)) for s in (-1, 1)]
    small = put(join(rod(2.4, (0, 0, -6), (0, 0, 9)), prism(polygon(6, 8), 0, 4)), (-19, 0, z - 6))
    return put(group(studs + [small]), (x, y, 0), (0, 0, 1), (.8, .6, 0))


def starter_bolts():
    z = T["flange"] + 10
    return group([put(hex_bolt(10, 35, 16), (x, y, z)) for x, y in STARTER_BOLTS])


# --- Voltage regulator --------------------------------------------------------------------------------------------------------
def regulator():
    """Metal can over a base plate with two ears, terminals at the rear. Its own frame: x ahead, y down the slope, z out of its face."""
    R = M.REGULATOR
    (long, wide, deep), (r, q), (b0, b1, out, below), (low, plate, holes) = R["size"], R["corners"], R["block"], R["base"]
    face = arc((r, r), r, 180, 270, 6) + arc((wide - r, r), r, 270, 360, 6) + arc((wide - q, long - q), q, 0, 90, 4) + arc((q, long - q), q, 90, 180, 4)
    can = join(round_off(prism(face, -deep, 0), 3, ">Z"), prism(rounded(-1, wide + 1, -1, long + 1, 5), -deep - 1.5, -deep), prism(rounded(1, wide - 1, 1, long - 1, 5), -low, -deep))
    base = cut(prism(plate, -low - 1.5, -low), *[rod(3.2, (x, y, -low - 2), (x, y, 0)) for x, y in holes])
    block = cut(box(-out, 5, b0, b1, -below - 7, -below), *[box(-out - 1, -out + 6, k, k + 6, -below - 8, -below + 1) for k in np.linspace(b0 + 7, b1 - 13, 2)])
    screws = [cut(rod(4, (x, y, -1), (x, y, 1.5)), box(x - 5, x + 5, y - .6, y + .6, .6, 2)) for x, y in R["screws"]]
    return [put(part, R["corner"], np.cross(R["ahead"], R["down"]), R["ahead"]) for part in (join(can, base, block), *screws)]


AT, ST = ((ax, ay, 0), (0, 0, 1), (1, 0, 0)), ((*T["at"], 0), (0, 0, 1), (1, 0, 0))

PARTS = [
    Part("battery", "Battery 12 V 65 Ah (Uboldi)", "Batería 12 V 65 Ah", lambda: [*battery(), handle(), *flap(1)], "battery case", "scan", "rim and lid measured on the scan, 1 to 2 mm off, its case in three photos, 2 mm; its lower edge estimated", (-160, 420, 60), 1, [(196, "1")], "car"),
    Part("battery-positive-cover", "Plus terminal cover", "Tapa del borne positivo", lambda: flap(0), "red plastic", "scan", "stands open on this car; corners measured in four photos, 1 mm off", (-160, 560, 60), 1, [], "car"),
    Part("battery-clamp-positive", "Battery clamp, plus", "Borne positivo", lambda: clamp(0), "brass", "scan", "post, stud, wing nut and bolt measured in three photos, 1 mm off", (-160, 620, 60), 1, [], "car", id="battery-clamp"),
    Part("battery-clamp-negative", "Battery clamp, minus", "Borne negativo", lambda: clamp(1), "brass", "scan", "its bolt seen in two photos, 2 mm off; the rest hidden under its cover and taken to be like the other one", (-160, 620, 60), 1, [], "car", id="battery-clamp"),
    Part("battery-cable-positive", "Cable from battery to starter", "Cable positivo de batería a arranque", positive_cable, "rubber", "scan", "upper half measured in six photos, 1 mm off; hidden below, its way over the chassis rail to the starter is estimated", (-300, 160, 0), 2, [(196, "7")], "car"),
    Part("battery-cable-negative", "Earth cable from battery to block", "Cable de masa de batería a block", negative_cable, "rubber", "scan", "measured in three photos, 3 mm off; place of its bolt on the block good to 15 mm", (-300, 60, 160), 2, [(196, "6")], "car"),
    Part("alternator-housing", "Alternator housing with diodes", "Tapas de alternador con diodos", alternator_housings, "cast aluminium", "scan", "axis, seams and bolt measured in two photos from underneath, 1 to 3 mm off", (-300, -160, 120), 9, [(281, "1"), (283, "6"), (283, "23")], place=AT),
    Part("alternator-stator", "Alternator stator", "Estator de alternador", alternator_stator, "dark steel", "scan", "outer size measured with the housing, inside estimated", (-300, -160, 260), 10, [(283, "15")], place=AT),
    Part("alternator-rotor", "Alternator rotor", "Rotor de alternador", alternator_rotor, "steel", "estimated", "inside the housing; proportions of the drawing", (-300, -160, 420), 11, [(283, "11")], place=AT),
    Part("alternator-fan", "Alternator fan", "Ventilador de alternador", alternator_fan, "zinc-plated steel", "scan", "seen in photo 161934", (-300, -160, 540), 8, [(283, "5")], place=AT),
    Part("alternator-pulley", "Alternator pulley", "Polea de alternador", alternator_pulley, "steel", "scan", "in the plane of the measured belt; its radius follows from the belt's length of 993 mm", (-300, -160, 620), 7, [(283, "4")], place=AT),
    Part("alternator-bracket", "Alternator bracket", "Soporte de alternador", alternator_bracket, "cast iron", "scan", "outline and underside measured in two photos from underneath, 2 to 4 mm off; its foot on the block is hidden", (-150, -160, 60), 13, [(281, "5")]),
    Part("alternator-strap", "Belt adjusting strap, with the alternator's bolts", "Soporte de ajuste de correa y tornillos de alternador", lambda: [alternator_strap(), *alternator_bolt()], "steel", "drawing", "strap from the drawing, hidden on the car; lower bolt M10 x 110 (catalogue p. 282) measured from underneath", (-260, 40, 160), 8, [(281, "7"), (281, "1"), (281, "9")]),
    Part("starter-motor", "Starter motor body", "Motor de arranque, carcasa", starter_body, "dark steel", "scan", "Indiel; end cover measured in three photos from underneath, good to 12 mm; length from the drawing", (-260, -220, 60), 8, [(286, "1"), (286, "3")], place=ST),
    Part("starter-nose", "Starter drive housing", "Cubreimpulsor de arranque", lambda: [starter_nose(), starter_bolts()], "cast aluminium", "drawing", "shop photo DIP101165 and the drawing; its flange stands on the engine's rear plate", (-260, -220, -160), 10, [(286, "12"), (286, "2")], place=ST),
    Part("starter-drive", "Starter pinion with clutch", "Impulsor (bendix) de arranque", starter_drive, "steel", "drawing", "shop photo Z238; tooth size as on the ring gear, estimated", (-260, -220, -280), 11, [(286, "10")], place=ST),
    Part("starter-armature", "Starter armature", "Inducido de arranque", starter_armature, "copper", "estimated", "inside the body; proportions of the drawing", (-260, -220, 260), 9, [(286, "9")], place=ST),
    Part("starter-solenoid", "Starter solenoid", "Solenoide de arranque", solenoid, "steel", "scan", "axis from its stud, seen in two photos from underneath", (-330, -120, 60), 7, [(286, "14")], place=ST),
    Part("starter-solenoid-cap", "Solenoid cap with terminals", "Tapa y bornes de solenoide", lambda: [solenoid_cap(), solenoid_studs()], "black plastic", "scan", "shop photo DIPCS1009, place from two photos", (-330, -120, 160), 6, [(286, "14")], place=ST),
    Part("voltage-regulator", "Voltage regulator", "Regulador de voltaje", regulator, "green-grey painted steel", "scan", "under the washer tank; its face, terminal block and screws measured in three photos, 1 to 2 mm off; base plate from shop photo REAZ12V, 6 mm in depth", (-120, 300, 0), 4, [(196, "14")], "car"),
]
