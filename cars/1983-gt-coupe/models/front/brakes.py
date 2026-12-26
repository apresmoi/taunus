"""Hubs, bearings, discs, calipers, pads, shields and hoses, for the driver's side."""
import cadquery as cq
import numpy as np
from scipy.optimize import minimize

import measurements as M
from shapes import (bar, block, bolt, cad, common, cut, drum, hexagon, join, lathe, limb, ring, rod, round_corners, sheet, smooth, surface, sweep, turned, unit, vec)
from suspension import BEARING_AT, CALIPER_AT, SHIELD_BOLTS, X, Y, Z

HY, HZ = M.HUB[1:]
MID = M.DISC_MIDDLE
FACE = MID + M.DISC_T / 2                                           # outer face of the disc
HAT = MID - M.DISC_T / 2 + M.DISC_HEIGHT                            # face of the hat, bolted to the hub from behind
PAD_R = (M.DISC_R + M.DISC_IN) / 2                                  # radius at which the pads press
THICK = M.DISC_T / 2 + M.PAD[2]                                     # back of a new pad, from the middle of the disc
AT = vec(MID, HY, HZ - PAD_R)                                       # middle of the caliper: straight behind the axle


def axle(x):
    return vec(x, HY, HZ)


def round_axle(radius, angles, x=0.):
    return [vec(x, HY + radius * np.sin(a), HZ + radius * np.cos(a)) for a in angles]


STUD_ANGLES = [(k + .5) * np.pi / 2 for k in range(M.STUDS)]
DISC_ANGLES = [k * np.pi / 2 for k in range(4)]


# --- Hub -------------------------------------------------------------------------------------------------------------------
def hub():
    """Turned casting: flange for the wheel, a second one for the disc, seats for two bearings."""
    f, r1, r2 = M.HUB_FACE, M.BEARING_IN[1], M.BEARING_OUT[1]
    a, b = BEARING_AT[0], BEARING_AT[1]
    x = lambda v: v - 680.
    body = lathe(axle(680), X, [(x(678.5), M.SEAL[1] + .1), (x(678.5), 32.2), (x(680), 33.4), (x(HAT), 33.7), (x(HAT), 57), (x(HAT + 9), 57), (x(HAT + 10), 40), (x(f - 10), 38), (x(f - 9), 73.5), (x(f - 8), 75),
                                 (x(f - 1), 75), (x(f), 74), (x(f), 31.6), (x(f + 6), 31), (x(f + 6), 24.2), (x(f - 4), 24.2), (x(f - 4), r2 + .1), (x(b - 14.5), r2 + .1), (x(b - 14.5), 16.5), (x(a + 15), 16.5), (x(a + 15), r1 + .1), (x(a + .6), r1 + .1), (x(a + .6), M.SEAL[1] + .1)])
    for p in round_axle(M.DISC_BOLTS, DISC_ANGLES, HAT):
        body = body.cut(rod(p - X * 5, p + X * 20, 5.2))
    for p in round_axle(M.STUD_CIRCLE, STUD_ANGLES, f):
        body = body.cut(rod(p - X * 30, p + X * 5, 6.35))
    for a4 in DISC_ANGLES:                                             # the disc's flange has four lobes
        q = axle(HAT + 4.5) + vec(0, np.sin(a4 + np.pi / 4), np.cos(a4 + np.pi / 4)) * 63
        body = body.cut(rod(q - X * 7, q + X * 7, 19))
    return cad(body)


def bearing(inner):
    """Taper roller bearing: inner ring, rollers in their cage, outer ring."""
    bore, out, wide = M.BEARING_IN if inner else M.BEARING_OUT
    s = 1 if inner else -1
    base = axle(BEARING_AT[0] if inner else BEARING_AT[1])
    d = X * s
    mid = (bore + out) / 2
    cone = lathe(base, d, [(0, bore), (0, mid - .6), (2, mid - .2), (2.4, mid - 1.2), (wide - 2.4, mid - 3.6), (wide - 2, mid - 2.8), (wide - .4, mid - 2.8), (wide - .4, bore)])
    cup = lathe(base, d, [(3, mid + 5.2), (3, out), (wide, out), (wide, mid + 2.4)])
    solids, n = [cone, cup], 13
    slope = np.arctan2(2.4, wide - 4.8)
    for k in range(n):
        a = 2 * np.pi * k / n
        e = vec(0, np.sin(a), np.cos(a))
        p, q = base + d * 3.4 + e * (mid + 1.75), base + d * (wide - 2.9) + e * (mid + 1.75 - 2.4)
        solids.append(rod(p, q, 2.45))
    return cad(*solids, tolerance=.25, angle=.62)


def inner_bearing():
    return bearing(True)


def outer_bearing():
    return bearing(False)


def hub_nut():
    """Grease cap, split pin, nut lock, nut and washer in front of the outer bearing, and the seal behind the inner one."""
    f, b, t = M.HUB_FACE, BEARING_AT[1], M.SPINDLE_THREAD
    solids = [ring(axle(b + .3), axle(b + 3.3), 17, t + .15), hexagon(axle(b + 3.5), X, 27, 9.5, t + .1)]
    lock = cq.Workplane(cq.Plane(origin=tuple(axle(b + 5.5)), xDir=(0, 1, 0), normal=(1, 0, 0))).circle(18.6).circle(15.75).extrude(8.4)
    crown = ring(axle(b + 13.2), axle(b + 14.4), 18.6, t + .6)
    pin = rod(axle(b + 16) - Y * 15, axle(b + 16) + Y * 15, 1.5)
    cap = lathe(axle(f), X, [(-3.5, 22.3), (-3.5, 24.1), (6.4, 24.1), (6.4, 25.4), (8, 25.4), (8.4, 23.6), (12.6, 21), (15.4, 14), (16, 0), (14.6, 0), (14, 13.2), (11.4, 19.6), (7, 22.3)])
    return cad(*solids, lock, crown, pin, cap)


def oil_seal():
    """Behind the inner bearing: a steel ring with a rubber lip that runs on the knuckle."""
    i, o, w = M.SEAL
    return cad(lathe(axle(BEARING_AT[0] - .5), -X, [(0, i + .3), (0, i + 3), (3.6, i + 4.2), (w - 1.6, i + 4.2), (w - 1.6, o - 1.6), (0, o - 1.6), (0, o - .05), (w, o - .05), (w, i + 1.6), (3, i + .3)]))


def studs():
    """Four wheel studs, pressed in from behind the flange."""
    f = M.HUB_FACE
    return cad(*(lathe(p, X, [(-15.4, 0), (-15.4, 9), (-9.9, 9), (-9.9, 6.2), (-1, 6.2), (0, 5.9), (32, 5.9), (34, 4.8), (34, 0)]) for p in round_axle(M.STUD_CIRCLE, STUD_ANGLES, f)))


# --- Disc, caliper, pads -------------------------------------------------------------------------------------------------------
def disc():
    r, i, t = M.DISC_R, M.DISC_IN, M.DISC_T
    b = MID - t / 2
    h = M.DISC_HEIGHT
    body = lathe(axle(b), X, [(0, i), (0, r - .8), (.8, r), (t - .8, r), (t, r - .8), (t, i), (h - 2, 63), (h, 61.5), (h, M.DISC_BORE), (h - 7, M.DISC_BORE), (h - 7, 56), (5, i - 7.6)])
    for p in round_axle(M.DISC_BOLTS, DISC_ANGLES, HAT):
        body = body.cut(rod(p - X * 12, p + X * 3, 5.2))
    solids = [body]
    for p in round_axle(M.DISC_BOLTS, DISC_ANGLES, HAT - 7):
        solids.append(bolt(p, X, 14, 6, 21, 5, 1.2))
    return cad(*solids, tolerance=.25, angle=.4)


def caliper():
    """Two halves bolted together over the disc's edge, one bore in each, open behind so that the pads can be drawn out."""
    m, half = AT, 59.
    r_out = 147.5                                                          # stays inside the wheel
    radius = lambda p: np.hypot(p[:, 1] - HY, p[:, 2] - HZ)
    long = M.PAD[0] / 2
    shape = round_corners([(-80, 14), (-72, -36), (-46, -62), (46, -62), (72, -36), (80, 14), (56, 38), (-56, 38)], 14, 4)      # height, and depth from the piston towards the axle
    body = sheet(m, Y, Z, shape, -38, half, 6)                                                       # [m] inwards of this there is only the cylinder
    waist = [block(m + X * s * (half + 6) + Y * t * 71, (27, 31, 90), edge=8) for s in (1, -1) for t in (1, -1)]               # each half is narrower beside its cylinder
    cylinders = [drum(m + X * s * 16, m + X * s * half, M.CALIPER_BORE + 8.5, 5) for s in (1, -1)]
    body = common(join(cut(body, *waist, k=8), *cylinders, k=8), lambda p: radius(p) - r_out, k=5)
    disc_room = lambda p: np.maximum(np.abs(p[:, 0] - m[0]) - M.DISC_T / 2 - 3, radius(p) - M.DISC_R - 3.5)
    window = block(vec(m[0], HY, HZ - 116), (THICK + .9, long + 1, 50))
    ear = CALIPER_AT[0][0] + 14.1                                          # outer side of the knuckle's ears: the caliper's lugs lie against it
    lugs = [join(drum(q + X * 14, q + X * 31, 15.5, 2), limb([q + X * 23, q + X * 23 + (m - q) * (0, .35, .75)], [9, 9]), k=8) for q in CALIPER_AT]
    solid = join(body, common(join(*lugs), lambda p: ear - p[:, 0]), k=6)
    tools = [disc_room, window, drum(m - X * (THICK + M.PISTON + 1.5), m + X * (THICK + M.PISTON + 1.5), M.CALIPER_BORE + .25)]
    tools += [drum(m + X * s * (THICK - 1), m + X * s * (THICK + 6.4), M.CALIPER_BORE + 4) for s in (1, -1)]                            # dust seals
    tools += [common(join(drum(q - X * 60, q + X * 16, 17.5), limb([vec(M.UPRIGHT_FACE - 13, HY + s * 24, HZ - 16), q + X * 7], [18, 16])), lambda p: p[:, 0] - ear) for s, q in zip((1, -1), CALIPER_AT)]      # the knuckle's ears and ribs, the bolts' heads
    tools += [drum(q, q + X * 40, 6.3) for q in CALIPER_AT]
    tools += [drum(vec(m[0] - half - 5, y, z), vec(m[0] + half + 5, y, z), 3.2) for y, z in PINS]
    solid = common(cut(solid, *tools), clear_of_hub)
    mesh = surface(solid, m - (70, 92, 62), m + (66, 92, 66), 1.6, 3700)
    solids = [bolt(q - X * 3.2, X, 19, 10, 33, 6, 2.4) for q in CALIPER_AT]
    solids += [rod(vec(m[0] - half + 21, y, z), vec(m[0] + half - 17, y, z), 3).union(rod(vec(m[0] - half + 18, y, z), vec(m[0] - half + 21, y, z), 5)) for y, z in PINS]
    solids += [bolt(m + vec(half - 21 + .2, s * 62, dz), -X, 14, 7, 30, 5) for s in (1, -1) for dz in (-14, 12)]
    solids.append(lathe(m + vec(-38, 64, 14), -X, [(-8, 0), (-8, 5), (4, 5), (4, 3.4), (12, 3.4), (12, 4.2), (15, 3.6), (15, 0)]))      # bleed screw
    return mesh + cad(*solids, tolerance=.5, angle=.9)


def clear_of_hub(p):
    """Keeps the caliper away from the splash shield's middle, the disc's hat, the hub and its flange."""
    needed = np.interp(p[:, 0], [MID, MID + .1, HAT + 1, HAT + 1.1, M.HUB_FACE - 12, M.HUB_FACE - 11.9], [63, 73, 73, 61, 61, 78.5])
    return needed - np.hypot(p[:, 1] - HY, p[:, 2] - HZ)


PINS = [(HY + s * 41.7, HZ - M.PAD_TOP + 6.9) for s in (1, -1)]             # [w] y and z of the two pins through the pads' outer holes


def pistons():
    m, solids = AT, []
    r, long = M.CALIPER_BORE, M.PISTON
    for s in (1, -1):
        start = THICK + .3
        solids.append(lathe(m + X * s * start, X * s, [(0, r - 5), (0, r - 1.6), (3.4, r - 1.6), (3.4, r - 3.2), (6.4, r - 3.2), (6.4, r), (long - 1, r), (long, r - 1), (long, 0), (long - 4, 0), (long - 4, r - 5)]))
        solids.append(ring(m + X * s * (start + 1.2), m + X * s * (start + 5.6), r + 3.7, r + .05, 1))                   # dust seal
    return cad(*solids)


# Outline of the large pad as Mazfren draws it: half its length, then down from the top [w]
PAD_PLATE = [(49.1, 0), (49.1, 59.8), (39.3, 58.9), (24.5, 67.5), (12, 62), (0, 60.4)]
PAD_LINING = [(0, 11.6), (16, 12.8), (32, 16.4), (47, 22.4), (47, 57.6), (39, 57), (24.5, 65.4), (12, 60), (0, 58.6)]


def pads():
    """Two pads: friction block on a steel plate with three holes along its outer edge."""
    solids, (_, _, thick) = [], M.PAD
    both = lambda half: half + [(-a, b) for a, b in half[::-1] if a]
    for s in (1, -1):
        at = lambda x: cq.Plane(origin=(MID + s * x, HY, HZ - M.PAD_TOP), xDir=(0, 1, 0), normal=(s, 0, 0))
        flip = float(at(0).yDir.z)                                        # the plane's second direction may point forwards or back
        draw = lambda x, points, deep: cq.Workplane(at(x)).polyline([(a, b * flip) for a, b in points]).close().extrude(deep)
        lining = draw(M.DISC_T / 2 + .25, both(PAD_LINING), thick - 5.2)
        plate = draw(THICK - 5, both(PAD_PLATE), 5).edges("|X").fillet(1.5)
        for y, z in PINS:
            plate = plate.cut(cq.Workplane(at(THICK - 6)).center(y - HY, (z - HZ + M.PAD_TOP) * flip).slot2D(7.6, 6.6).extrude(8))
        plate = plate.cut(rod(vec(MID + s * 5, HY, HZ - M.PAD_TOP + 6.9), vec(MID + s * 40, HY, HZ - M.PAD_TOP + 6.9), 3.1))
        solids += [lining, plate]
    return cad(*solids)


# --- Splash shield, hose --------------------------------------------------------------------------------------------------------------
def shield():
    f, R = M.UPRIGHT_FACE + .2, M.SHIELD_R
    t = 2.2
    x = lambda p: p[:, 0]
    rad = lambda p: np.hypot(p[:, 1] - HY, p[:, 2] - HZ)
    dish = turned(axle(0), X, [(f, 47 - 13), (f, 60), (f + 11.5, 70), (f + 11.5, 118), (f + 15, R - 1), (f + 23, R), (f + 23, R - t), (f + 16, R - t - 1.6), (f + 11.5 + t, 117), (f + 11.5 + t, 68.5), (f + t, 58.5), (f + t, 47 - 13)])
    angle = lambda p: np.degrees(np.arctan2(p[:, 1] - HY, p[:, 2] - HZ))                      # 0 straight ahead, 180 behind
    embossed = []
    for a0 in (90, -105):                                                                      # two pressed fields, above and below the axle; the lower one behind the drain hole
        c = np.radians(a0)
        p0 = axle(f + 11.5) + vec(0, np.sin(c), np.cos(c)) * 95
        n1, n2 = vec(0, np.sin(c), np.cos(c)), vec(0, np.cos(c), -np.sin(c))
        embossed.append(cut(sheet(p0, n2, n1, round_corners([(-30, -15), (30, -15), (24, 15), (-24, 15)], 8), -3, 3), sheet(p0, n2, n1, round_corners([(-26, -11), (26, -11), (20, 11), (-20, 11)], 6), -6, 6)))
    ribs = [common(e, lambda p: np.abs(x(p) - f - 10.5) - 2.6) for e in embossed]
    solid = join(dish, *ribs, k=3)
    gap = lambda p: np.maximum(np.maximum(-(np.abs(angle(p)) - 128) * rad(p) * np.pi / 180, 58.5 - rad(p)), -99)          # behind the axle, where the caliper sits
    hole = vec(*M.SHIELD_HOLE)
    openings = [sheet((0, 0, 0), Z, Y, round_corners(p, 4), -700, 700) for p in (M.SHIELD_NOTCH, M.SHIELD_OPENING)]
    tools = [gap, *openings, drum((640, hole[1], hole[2]), (690, hole[1], hole[2]), 9)] + [drum(p - X * 9, p + X * 9, 4.4) for p in round_axle(45, SHIELD_BOLTS, f)]
    solid = cut(solid, *tools)
    mesh = surface(solid, (f - 3, HY - R - 4, HZ - R - 4), (f + 27, HY + R + 4, HZ + R + 4), 1.35, 2600)
    screws = [bolt(p + X * (t + .1), -X, 13, 5.5, 16, 4, 1.4) for p in round_axle(45, SHIELD_BOLTS, f)]
    return mesh + cad(*screws, tolerance=.5, angle=.9)


HOSE_FROM, EAR = vec(*M.HOSE_BRACKET), vec(*M.HOSE_EAR)
HOSE_AWAY = unit(vec(*M.HOSE_LEAVES))                                        # from the ear, away from the caliper
HOSE_TO = EAR + HOSE_AWAY * 1.5


def hang(a, da, b, db, long, n=32):
    """A hose of a given length that leaves a along da and arrives at b along db: the curve that bends it least."""
    ds, reach, t = long / n, long * .42, np.linspace(0, 1, n + 1)[:, None]
    p = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * (a + da * reach) + 3 * (1 - t) * t ** 2 * (b - db * reach) + t ** 3 * b
    p[1], p[-2] = a + da * ds, b - db * ds

    def effort(free):
        p[2:-2] = free.reshape(-1, 3)
        bend, step = p[2:] - 2 * p[1:-1] + p[:-2], np.diff(p, axis=0)
        size = np.linalg.norm(step, axis=1)
        pull = (80 * (size - ds) / size)[:, None] * step
        slope = np.zeros_like(p)
        slope[2:] += 2 * bend
        slope[1:-1] -= 4 * bend
        slope[:-2] += 2 * bend
        slope[1:] += pull
        slope[:-1] -= pull
        return (bend ** 2).sum() + 40 * ((size - ds) ** 2).sum(), slope[2:-2].ravel()

    p[2:-2] = minimize(effort, p[2:-2].ravel(), jac=True, method="L-BFGS-B", options=dict(maxiter=4000, maxfun=6000, ftol=1e-12, gtol=1e-7)).x.reshape(-1, 3)
    return p


def brake_hose(end=HOSE_TO, away=HOSE_AWAY):
    """Flexible hose from the bracket in the wheel house, where the steel pipe ends, to the ear of the bracket on the caliper."""
    start, top, foot = HOSE_FROM, 32., 21.                                   # as far as its two ends are stiff
    path = np.vstack([start - Y * 8, hang(start - Y * top, -Y, end + away * foot, -away, M.HOSE_LONG - top - foot), end + away * 5])
    fittings = [hexagon(start - Y * 7.3, -Y, 15, 8, 4.9), ring(start - Y * 15, start - Y * top, 7, 4.95, 1), rod(end - away * 12, end + away * 6.4, 4.8),
                hexagon(end + away * .2, away, 14, 6, 4.9), ring(end + away * 6.2, end + away * 20, 6.4, 4.95, 1)]
    return {"": cad(*fittings), ":rubber": sweep(path, 4.8, 8)}


def hose_bracket():
    """Pressing under the caliper's two bolts. It reaches inwards over the end of the cylinder, and its ear holds the hose."""
    flat = CALIPER_AT[0][0] - 1.6
    start, end = vec(621, HY, 1228.5), EAR - unit(np.cross(HOSE_AWAY, Y)) * 12.5               # of the sloping part, front to back
    long = np.linalg.norm((end - start)[[0, 2]])
    d = (end - start)[[0, 2]] / long
    along = lambda p: (p[:, [0, 2]] - start[[0, 2]]) @ d
    off = lambda p: (p[:, [0, 2]] - start[[0, 2]]) @ (d[1] * -1, d[0])                        # towards the caliper
    beside = lambda p: np.abs(p[:, 1] - np.interp(along(p), [0, long], [HY + 1, EAR[1]])) - np.interp(along(p), [0, long], [38, 16.5])
    slope = lambda p: np.maximum.reduce([np.abs(off(p)) - 1.3, beside(p), -along(p) - 1.5, along(p) - long - 1])
    walls = lambda p: np.maximum.reduce([np.abs(beside(p) + 1.3) - 1.3, off(p) - 8, -off(p) - 1.3, 15 - along(p), along(p) - long + 4])                 # behind the bolts' heads
    step = block(vec((flat + start[0]) / 2, HY + 1, 1230.5), ((flat - start[0]) / 2 + 1.3, 28, 1.3))
    base = join(block(vec(flat, HY, 1236), (1.4, M.CALIPER_BOLTS / 2, 6.5)), *(drum(q - X * 3, q - X * .2, 13) for q in CALIPER_AT))
    u = unit(np.cross(HOSE_AWAY, Y))
    ear = sheet(EAR, u, np.cross(HOSE_AWAY, u), round_corners([(-13.5, -16.5), (13.5, -16.5), (13.5, 16.5), (-13.5, 16.5)], 6), -1.4, 1.4)
    solid = cut(join(base, step, slope, walls, ear, k=2.5), *(drum(q - X * 9, q + X * 9, 6.8) for q in CALIPER_AT), drum(EAR - HOSE_AWAY * 9, EAR + HOSE_AWAY * 9, 5.6))
    mesh = surface(solid, (566, 218, 1128), (645, 342, 1248), 1.1, 640)
    return mesh + cad(ring(EAR - HOSE_AWAY * 3.2, EAR - HOSE_AWAY * 1.6, 8, 5), hexagon(EAR - HOSE_AWAY * 3.3, -HOSE_AWAY, 15, 5, 4.95))


def caliper_pipe():
    """Short steel pipe from the hose's end at that ear, up and over into the top of the caliper."""
    x, z = M.CALIPER_PORT
    port, a = vec(x, HY + M.CALIPER_BORE + 8.7, z), HOSE_AWAY
    path = smooth([port + Y * 8, port + Y * 31, port + vec(-5, 39, -3), port + vec(-11, 34, -7), port + vec(-16, 9, -12), port + vec(-19, -16, -14), EAR - a * 25, EAR - a * 13], 4)      # [1] as far as its bend
    return sweep(path, 2.4, 6) + cad(hexagon(port + Y * .1, Y, 11, 13, 2.45), hexagon(EAR - a * 10.8, -a, 11, 11, 2.45))
