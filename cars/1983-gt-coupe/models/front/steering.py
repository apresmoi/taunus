"""Steering wheel, column, joints, rack and pinion, tie rods, pump and hoses."""
import cadquery as cq
import numpy as np

import measurements as M
from shapes import (Mesh, ball, bar, bent, block, bolt, cad, common, cut, drum, frame, hexagon, join, lathe, limb, mirrored, outline, oval, plane, ring, rod,
                    round_corners, rounded, sheet, smooth, surface, sweep, turned, unit, vec)
from suspension import COLUMN, COLUMN_END, KINGPIN, PINION, PINION_AXIS, RACK_BOLTS_Z, SADDLE, STEER_EYE, X, Y, Z

RACK_LINE = vec(0, *M.RACK)
ROD_END = vec(*M.ROD_END)
INNER = vec(M.RACK_BALL, *M.RACK)                       # ball joint at the end of the rack
ROD = unit(ROD_END - INNER)                             # along the tie rod, outwards
WHEEL = vec(*M.WHEEL_CENTRE)
ACROSS = unit(np.cross(Y, COLUMN))                      # in the wheel's plane, to the car's left
UP = np.cross(COLUMN, ACROSS)
COUPLING = PINION + PINION_AXIS * M.COUPLING_AT


# --- Steering wheel and column ------------------------------------------------------------------------------------------
def on_wheel(p):
    """Places as seen on the wheel: across, up, and behind the plane of its rim."""
    q = p - WHEEL
    return q @ ACROSS, q @ UP, q @ COLUMN


def wheel_at(a, b, c=0.):
    return WHEEL + ACROSS * a + UP * b + COLUMN * c


def steering_wheel():
    r, tube = M.WHEEL_R - M.WHEEL_TUBE, M.WHEEL_TUBE
    face, back = M.WHEEL_FACE, M.WHEEL_BACK

    def rim(p):
        a, b, c = on_wheel(p)
        return np.hypot(np.hypot(a, b) - r, c) - tube

    def spoke(shape):
        """A flat arm, hollow behind, that widens into the rim and lies flush with it."""
        edge = outline(round_corners(shape, 3))
        r0, c0, r1, c1 = M.WHEEL_DISH

        def f(p):
            a, b, c = on_wheel(p)
            front = c0 + (c1 - c0) * np.clip((np.hypot(a, b) - r0) / (r1 - r0), 0, 1) ** 1.15
            deep = M.WHEEL_SPOKE_DEEP - 14 * np.clip((b - 38) / 24, 0, 1)                 # the upper ones are thinner at their upper edge
            return rounded(edge(np.stack([np.abs(a), b], 1)), np.maximum(front - c, c - front - deep), 3.5)
        return f

    hub = turned(wheel_at(0, 0, M.WHEEL_HUB), COLUMN, [(10, 0), (10, 34), (44, 26), (62, 25), (62, 0)])
    arms = join(join(*(spoke(shape) for shape in M.WHEEL_SPOKES)), rim, k=9)
    arms = cut(join(arms, hub, k=5), drum(wheel_at(0, 0, M.WHEEL_HUB + 34), wheel_at(0, 0, M.WHEEL_HUB + 80), 11.4), drum(wheel_at(0, 0, M.WHEEL_HUB + 13), wheel_at(0, 0, M.WHEEL_HUB + 56.5), 15))
    box = np.array([wheel_at(a * 190, b * 190, c) for a in (1, -1) for b in (1, -1) for c in (-16, 78)])
    wheel = surface(arms, box.min(0) - 4, box.max(0) + 4, 1.7, 9000)

    collar, ends = M.WHEEL_COLLAR
    return wheel + pad() + cad(lathe(WHEEL, COLUMN, [(M.WHEEL_BACK - 4, collar - 3), (M.WHEEL_BACK - 4, collar + 1.5), (ends - 1.5, collar), (ends, collar - 1.5), (ends, collar - 3)]), angle=.2)


def pad():
    """The cover in the middle with the horn push in its socket. Its soft edges make the seams to the spokes."""
    deep, radius = M.WHEEL_BACK - M.WHEEL_FACE, M.HORN_RADIUS
    right = round_corners([(-20, M.WHEEL_PAD[0][1]), *M.WHEEL_PAD, (-20, M.WHEEL_PAD[-1][1])], 5)
    right = [tuple(corner) for corner in right if corner[0] > 0]
    plane = cq.Workplane(cq.Plane(origin=tuple(wheel_at(0, 0, M.WHEEL_FACE)), xDir=tuple(-ACROSS), normal=tuple(-COLUMN)))      # as the driver sees it
    cover = plane.polyline(right + [(-a, b) for a, b in right[::-1]]).close().extrude(-deep)
    cover = cover.faces(cq.selectors.DirectionMinMaxSelector(cq.Vector(*-COLUMN))).edges().fillet(3.4)
    # Between the spokes the face falls away, and turns round softly into the side.
    begins, high, low, falls = M.WHEEL_FLANK
    edge = M.WHEEL_PAD[2][0]
    fall = [(begins, 1), (begins, 0), (edge - 4, -falls * .85), (edge - 1.8, -falls - .3), (edge - .5, -falls - 2.2), (edge + .3, -falls - 5), (edge + 20, -falls - 5), (edge + 20, 1)]
    for side in (1, -1):
        flank = cq.Plane(origin=tuple(wheel_at(0, low, M.WHEEL_FACE)), xDir=tuple(ACROSS * side), normal=tuple(UP * side))
        cover = cover.cut(cq.Workplane(flank).polyline([(a, z) for a, z in fall]).close().extrude((high - low) * side))
    centre = wheel_at(0, 0, M.WHEEL_FACE)
    cover = cover.cut(lathe(centre, COLUMN, [(-1, 0), (-1, radius + 1.6), (0, radius + 1.6), (.9, radius + .8), (9, radius + .8), (9, 0)]))
    button = lathe(centre, COLUMN, [(.3, 0), (.6, radius * .6), (1.2, radius - 2.5), (2., radius - 1), (3.2, radius - .6), (12, radius - .6), (12, 0)])
    return cad(cover, angle=.3) + cad(button, angle=.16)


def horn_oval():
    """The bright edge and script on the horn button. Stroke drawing as on the badges in body/fittings.py."""
    w, h = M.HORN_OVAL
    centre = wheel_at(0, .5, M.WHEEL_FACE + .5)
    plane = cq.Plane(origin=tuple(centre), xDir=tuple(-ACROSS), normal=tuple(-COLUMN))
    edge = cq.Workplane(plane).ellipse(w / 2, h / 2).extrude(.65)
    hole = cq.Workplane(plane).ellipse(w / 2 - 1.1, h / 2 - 1.1).extrude(1.)
    badge = cad(edge.cut(hole), angle=.24)
    strokes = [
        [(25, 32, .5), (17, 24, 1.6), (12, 25, 3.6), (15, 33, 3.4), (23, 38, 2.4), (37, 38, 3.2), (56, 36, 4.8), (70, 40, 1.)],
        [(39, 37, 1.), (32, 30, 3.), (25, 18, 4.7), (16, 5, 5.), (7, 2, 3.), (4, 8, 3.4), (10, 16, .6)],
        [(20, 19, 1.), (31, 22, 1.8), (41, 25, 1.), (42, 29, 1.), (39, 26, 1.3), (41, 21, .5)],
        [(45, 20, 1.), (39, 19, 2.), (31, 9, 4.4), (32, 3, 4.), (38, 3, 2.), (46, 13, 2.), (46, 19, 1.8), (49, 14, 1.2), (54, 17, .8)],
        [(51, 15, 1.), (56, 19, 3.), (56, 14, 3.), (49, 2, 4.5), (59, 15, 2.), (66, 20, 3.), (65, 15, 3.), (67, 11, 2.), (74, 16, .9)],
        [(86, 16, 1.2), (82, 20, 2.), (74, 16, 3.8), (68, 7, 4.4), (70, 2, 3.), (78, 6, 1.5), (84, 15, 1.)],
        [(98, 32, 4.6), (89, 21, 4.), (80, 6, 4.1), (82, 2, 2.7), (91, 10, 1.)],
    ]
    for stroke in strokes:
        path = np.array([centre - ACROSS * ((x - 50) * w / 152) + UP * ((y - 20) * h / 68) - COLUMN * .4 for x, y, _ in stroke])
        badge += sweep(path, np.maximum(.15, np.array(stroke)[:, 2] * .105), 6)
    return badge


def on_column(t):
    return WHEEL + COLUMN * t


def column_tube():
    """The outer tube with its folds, which give way in a crash, its brackets and the head that carries the switches."""
    t0, t1 = 104., 575.
    r = 22.
    b0, b1 = M.COLUMN_BRACKET
    folds = np.arange(b1 + 8, 520, 16.)
    outer = [(t0, r), (b1, r)]
    for f in folds:
        outer += [(f, r), (f + 3.4, r + 3), (f + 6.6, r + 3), (f + 10, r)]
    outer += [(t1, r)]
    tube = lathe(WHEEL, COLUMN, [(t0, 14.5)] + outer + [(t1, 19.4), (t0 + 34, 19.4), (t0 + 34, 14.5)])
    p = cq.Plane(origin=tuple(on_column(150)), xDir=tuple(ACROSS), normal=tuple(COLUMN))          # under the cover of ../inside, which also has the lock
    head = cq.Workplane(p).rect(56, 46).extrude(30).edges(cq.selectors.ParallelDirSelector(cq.Vector(*COLUMN))).fillet(9).cut(rod(on_column(140), on_column(190), 21.9))
    # bracket under the dashboard's crossmember: a saddle of sheet, its two wings bent level where they reach it
    y, z0, z1 = M.DASH_BEAM
    y -= .2
    high = 27.                                                                      # of the wings over the middle of the tube
    bend = (y - WHEEL[1] - UP[1] * high) / COLUMN[1]                                # there they are as high as the crossmember
    saddle = [(-24, 1), (-22.6, -14), (22.6, -14), (24, 1), (34, high)], [(27.6, 0), (26, -17.6), (-26, -17.6), (-27.6, 0)]
    slope = lambda t, line, long: cq.Workplane(cq.Plane(origin=tuple(on_column(t)), xDir=tuple(ACROSS), normal=tuple(COLUMN))).polyline(line).close().extrude(long).cut(rod(on_column(b0 - 10), on_column(b1 + 10), 22.02))
    wings = slope(b0, [(-74, high), (-34, high), *saddle[0], (74, high), (74, high - 3.4), (36.4, high - 3.4), *saddle[1], (-36.4, high - 3.4), (-74, high - 3.4)], bend - b0)
    rest = slope(bend, [(-34, high), *saddle[0], (37.6, high), *saddle[1], (-37.6, high)], b1 - bend)
    z = (on_column(bend) + UP * high)[2]
    middle = np.mean(M.COLUMN_BOLTS)
    lips, screws = [], []
    for s, x in zip((-1, 1), M.COLUMN_BOLTS):
        flat = cq.Workplane(cq.Plane(origin=(middle + s * 54 + 20, 0, 0), xDir=(0, 0, 1), normal=(-1, 0, 0))).polyline([(z - 1.8, y - 3.4), (z - .5, y), (z1, y), (z1, y - 3.4)]).close().extrude(40)
        lips.append(flat.cut(rod((x, y - 10, (z0 + z1) / 2), (x, y + 10, (z0 + z1) / 2), 4.4)))
        screws.append(bolt((x, y - 3.5, (z0 + z1) / 2), Y, 13, 6, 26, 4, 2))
    return cad(tube, head, wings, rest, *lips, *screws)


def column_shaft():
    """Upper shaft: splines and nut for the wheel, two bearings, a square lower end for the joint."""
    n, end = M.WHEEL_HUB, M.COLUMN_LENGTH - 18
    shaft = lathe(WHEEL, COLUMN, [(n + 40, 0), (n + 40, 7), (n + 41, 8), (n + 56, 8), (n + 58, 9.4), (n + 80, 10.8), (108, 10.8), (109, 12.2), (150, 12.2), (152, 10.5), (end - 60, 10.5), (end - 58, 9.5), (end, 9.5), (end, 0)])
    nut = hexagon(on_column(n + 56), -COLUMN, 24, 12, 8.05)
    upper = ring(on_column(110), on_column(124), 14.3, 12.3)
    lower = ring(on_column(548), on_column(572), 19.2, 10.6, 2)
    return cad(shaft, nut, upper, lower)


def yoke(centre, along, pin, reach, tail, width=15., arm=17.):
    """One fork of a universal joint: two ears round the cross and a tail along the shaft."""
    a, b = unit(along), unit(pin)
    c = np.cross(a, b)
    ears = [cut(oval([centre + b * s * arm, centre + b * s * arm + a * reach], [width * .82, width * .82], [4.2, 4.2], c, 0), drum(centre + b * s * (arm - 8), centre + b * s * (arm + 8), 5.3)) for s in (1, -1)]
    base = oval([centre + a * reach - b * (arm - 2), centre + a * reach + b * (arm - 2)], [width * .8, width * .8], [5, 5], c, 0)
    return join(*ears, base, drum(centre + a * reach, centre + a * tail, 14, 2), k=6)


def intermediate_shaft():
    """From the column to the pinion: universal joint at the top, rubber coupling with its safety loop at the bottom."""
    top, low = COLUMN_END, COUPLING
    d = unit(low - top)
    pin = unit(np.cross(d, COLUMN)) if np.linalg.norm(np.cross(d, COLUMN)) > .02 else X
    other = unit(np.cross(d, pin))
    upper = yoke(top, -COLUMN, unit(np.cross(COLUMN, pin)), 22, 52, 15)
    lower = yoke(top, d, pin, 22, 34, 15)
    lower = cut(lower, drum(top + d * 24, top + d * 60, 9.6))
    upper = cut(upper, drum(top - COLUMN * 17.5, top - COLUMN * 60, 9.8), block(top - COLUMN * 44 + pin * 13, (30, 30, 1.6), np.array([COLUMN, pin, np.cross(COLUMN, pin)])))
    box = lambda c, r: (np.asarray(c) - r, np.asarray(c) + r)
    mesh = surface(upper, *box(top - COLUMN * 22, 46), 1.5, 1200) + surface(lower, *box(top + d * 14, 46), 1.5, 1200)
    q = unit(np.cross(COLUMN, pin))
    cross = cad(rod(top - pin * 20, top + pin * 20, 5), rod(top - q * 20, top + q * 20, 5), bolt(top - COLUMN * 44 + pin * 13 + np.cross(COLUMN, pin) * 15, -np.cross(COLUMN, pin), 13, 6, 34, 4))
    shaft = rod(top + d * 24.5, low - d * 26, 9.4)
    # coupling: a rubber block between two forks, each pinned to it at two corners
    u, v = frame(d, pin)
    rubber = cq.Workplane(plane(low - d * 12, d, u)).rect(56, 56).extrude(24).edges(cq.selectors.ParallelDirSelector(cq.Vector(*d))).fillet(13)
    rubber = rubber.cut(rod(low - d * 13, low + d * 13, 9))
    solids, corner = [rubber], 18.5
    for s in (1, -1):
        solids += [bolt(low - d * 17 + (u + v) * s * corner, d, 13, 5, 32, 4), bolt(low + d * 17 + (u - v) * s * corner, -d, 13, 5, 32, 4)]
    for sign, w in ((-1, unit(u + v)), (1, unit(u - v))):
        o = low + d * sign * 12.2
        plate = cq.Workplane(plane(o, d * sign, w)).slot2D(76, 22).extrude(4.6).cut(rod(o - d * 9, o + d * 9, 9 if sign > 0 else .1))
        solids.append(plate.union(ring(o + d * sign * 4.5, o + d * sign * (17.5 if sign > 0 else 30), 15, 9.7 if sign > 0 else 9.5, 1)))
    return mesh + cross + cad(shaft, *solids)


# --- Rack and pinion ------------------------------------------------------------------------------------------------------------
def rack_housing():
    r, x0, x1, x2 = M.RACK_TUBE
    y, z = M.RACK
    a = PINION_AXIS
    tube = lathe((x0, y, z), X, [(0, 19.5), (0, r + 2), (12, r + 2), (14, r), (x1 - x0 - 8, r), (x1 - x0 - 8, r + 2.6), (x1 - x0, r + 2.6), (x1 - x0, 19.5)])
    body = drum((x1 - 2, y, z), (x2 - 26, y, z), 21.5, 2)
    mouth = drum((x2 - 34, y, z), (x2, y, z), 26, 1.5)
    rib = oval([(x1, y - 19, z + 8), (136, y - 19, z + 8)], [4, 4], [6, 6], Y, 0)
    barrel = drum(PINION - a * 22, PINION + a * 62, 25, 3)
    valve = join(drum(PINION + a * 56, PINION + a * 118, 27, 3), *(drum(PINION + a * t, PINION + a * (t + 5), 29.5, 1.5) for t in (62, 86, 110)), k=2)
    neck = drum(PINION + a * 112, PINION + a * 130, 16, 2)
    front = unit(np.cross(X, a))
    front = front if front[2] > 0 else -front
    cover = drum(vec(M.PINION_X, y, z), vec(M.PINION_X, y, z) + front * 33, 21, 2)                      # over the spring that presses the rack on the pinion
    nut = drum(vec(M.PINION_X, y, z) + front * 30, vec(M.PINION_X, y, z) + front * 38, 14, 1)
    ports = [drum(p, p + n * 15, 9.5, 1) for p, n in PORTS]
    solid = join(join(body, mouth, barrel, cover, *ports, k=9), rib, valve, neck, nut, k=4)
    solid = common(solid, lambda p: np.where(p[:, 0] > 236, np.hypot(p[:, 1] - y, p[:, 2] - z) - 26, -9.))              # round where the gaiter sits
    solid = cut(solid, drum((x1 - 10, y, z), (x2 + 10, y, z), 14.4), drum(PINION + a * 60, PINION + a * 140, 10.6), drum((x2 - 20, y, z), (x2 + 10, y, z), 21.5))
    mesh = surface(solid, (x1 - 6, 190, 1240), (x2 + 6, 350, 1432), 1.6, 3600)
    shaft = lathe(PINION, a, [(100, 0), (100, 10.2), (134, 10.2), (135, 9.2), (150, 9.2), (151, 8.6), (174, 8.6), (175, 7.6), (175, 0)])
    pipes = []
    for path in TRANSFER_PIPES:
        pipes.append(sweep(bent(path, 14, 6), 3.2, 7))
    unions = [cad(rod(e - n * 6, e + n * 9, 8, 1).union(hexagon(e + n * 8.8, n, 14, 7)).union(rod(e + n * 15, e + n * 18, 4.5))) for e, n in CYLINDER_PORTS]
    out = mesh + cad(tube, shaft)
    for m in pipes + unions:
        out = out + m
    return out


_side = unit(np.cross(PINION_AXIS, X))
_side = _side if _side[1] > 0 else -_side                                     # square to the pinion, upwards and forwards
# four unions on the valve: 0 and 2 on the engine's side for the hoses, 1 and 3 on the wheel's side for the thin pipes
PORTS = [(PINION + PINION_AXIS * t + (_side * np.cos(w) + X * np.sin(w)) * 24, _side * np.cos(w) + X * np.sin(w)) for t, w in ((74, -.62), (74, .62), (98, -.62), (98, .62))]
_n = unit(vec(0, .64, .77))                                                      # [m] the cylinder's two unions lean forwards
CYLINDER_PORTS = [(vec(x, M.RACK[0] - 4, M.RACK[1] + 21.5), _n) for x in (-222., 1.5)]


def _pipes():
    """Two thin pipes from the valve to the ends of the cylinder. They run side by side in front of the housing and its clamps."""
    y, z = M.RACK
    (e, n), (f, _) = CYLINDER_PORTS
    (p, m), (q, k) = PORTS[1], PORTS[3]
    long = [e + n * 14, e + n * 27, vec(-194, y + 10, z + 40), vec(-128, y + 10, z + 40), vec(-60, y + 10, z + 30), vec(-24, y + 11, z + 30), vec(-4, y + 27, z + 37), vec(20, y + 26, z + 36), vec(60, y + 16, z + 36),
            vec(140, y + 16, z + 38), vec(200, y + 16, z + 38), vec(238, y + 40, z + 24), p + m * 34, p + m * 13]                                                     # [m] near the middle
    short = [f + n * 14, f + n * 24, vec(18, y + 14, z + 48), vec(60, y + 7, z + 38), vec(140, y + 7, z + 41), vec(206, y + 7, z + 41), vec(250, y + 30, z + 32), q + k * 36, q + k * 13]     # [1]
    return [long, short]


TRANSFER_PIPES = _pipes()


def rack_clamps():
    """Two clamps with their rubbers and bolts: they hold the rack down on the crossmember."""
    y, z = M.RACK
    solids, rubbers = [], []
    for s in (1, -1):
        x = s * M.RACK_CLAMP
        rubbers.append(ring((x - 21, y, z), (x + 21, y, z), 31, M.RACK_TUBE[0] + .8 if s < 0 else 22.3, 1.5))
        band = cq.Workplane("YZ", origin=(x - 17, 0, 0)).center(y, z).circle(34.2).circle(31.2).extrude(34).intersect(cq.Workplane("XY").box(60, 60, 90).translate((x, SADDLE + 30.7, z)))
        for k, h in ((1, RACK_BOLTS_Z[1]), (-1, RACK_BOLTS_Z[0])):
            foot = cq.Workplane("XY").box(34, 3.2, 38).translate((x, SADDLE + 2.3, z + k * 52.4)).edges("|Y").fillet(5).cut(rod((x - 40, y, z), (x + 40, y, z), 31.2)).cut(rod((x, SADDLE - 5, h), (x, SADDLE + 9, h), 5.2))
            band = band.union(foot)
            solids += [bolt((x, SADDLE + 4, h), -Y, 17, 7, M.RACK_CLAMP_BOLT, 5, 1.6), hexagon((x, SADDLE - 4.2, h), -Y, 17, 8, 5.05)]
        solids.append(band)
    return {"": cad(*solids), ":rubber": cad(*rubbers)}


def rack_bar():
    """The toothed bar with a ball socket on each end."""
    y, z = M.RACK
    b = M.RACK_BALL
    r = 12.7
    bar_ = rod((-b + 26, y, z), (b - 26, y, z), r, 1)
    n = unit(np.cross(X, PINION_AXIS))
    back = -n if np.dot(n, PINION - vec(M.PINION_X, y, z)) < 0 else n                       # towards the pinion
    flat = cq.Workplane(plane(vec(M.PINION_X, y, z) + back * (r - 2.6), back, X)).rect(150, 40).extrude(10)
    bar_ = bar_.cut(flat)
    pitch = 5.6
    teeth = cq.Workplane(plane(vec(M.PINION_X, y, z) + back * (r - 2.7), back, X))
    pts = [(-70 + pitch * i, 0) for i in range(26)]
    teeth = teeth.pushPoints(pts).rect(pitch * .5, 17).extrude(2.6)
    ends = [ring((s * (b - 31), y, z), (s * (b + 7), y, z), 18, 13.2, 1.5).cut(rod((s * (b - 12), y, z), (s * (b + 9), y, z), 14.2)).union(ring((s * (b - 32), y, z), (s * (b - 12), y, z), 17.8, 12.8)) for s in (1, -1)]
    return cad(bar_, teeth, *ends)


def gaiter(rest=None):
    """Rubber bellows between housing and tie rod with its two clips."""
    a = vec(M.GAITER[0] - 24, *M.RACK)
    small = INNER + ROD * ((M.GAITER[1] - INNER[0]) / ROD[0])
    r, big, tight = M.GAITER_R, 29.6, M.TIE_ROD_SHANK + 2.4
    n = 12
    inner = lambda t: np.interp(t, [0, .75, 1], [r - 6, r - 7, r - 12])
    outer = lambda t: np.interp(t, [0, .75, 1], [r, r - 1, r - 6])
    path, radii = [a, a + X * 18], [big, big]
    start, end = a + X * 24, small - ROD * 22
    for i in range(2 * n + 1):
        t = i / (2 * n)
        path.append(start + (end - start) * t)
        radii.append(outer(t) if i % 2 else inner(t))
    path += [small - ROD * 12, small + ROD * 6]
    radii += [tight + 2, tight + 2]
    skin = tube_wall(path, radii, 2., 18)
    clips = [ring(a + X * 5, a + X * 13, big + 1.6, big + .05), ring(small - ROD * 7, small + ROD * 1, tight + 3.6, tight + 2.05)]
    ear = cq.Workplane("XY").box(8, 10, 5).translate((a[0] + 9, a[1] + big + 5, a[2]))
    return {"": cad(*clips, ear), ":rubber": skin}


def tube_wall(path, radii, wall, sides):
    """A hollow bellows: outer skin, inner skin and the two rims."""
    path = np.asarray(path, float)
    u, v = frame(path[-1] - path[0])
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    circle = np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * v
    rows = [p + r * circle for p, r in zip(path, radii)] + [p + (r - wall) * circle for p, r in zip(path[::-1], np.asarray(radii)[::-1])]
    n, points, faces = len(rows), np.vstack(rows), []
    for i in range(n):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            c, d = ((i + 1) % n) * sides + j, ((i + 1) % n) * sides + (j + 1) % sides
            faces += [(a, b, d), (a, d, c)]
    return Mesh(points, faces)


def tie_rod():
    r, thin, tip = M.TIE_ROD_R, M.TIE_ROD_SHANK, M.TIE_ROD
    solids = [lathe(INNER, ROD, [(-12, 0), (-9, 9), (0, 12.6), (6, 11), (9.6, 8.2), (16, thin), (tip - M.TIE_ROD_THREAD - .7, thin), (tip - M.TIE_ROD_THREAD, r), (tip - 1, r), (tip, r - 1), (tip, 0)]),
              hexagon(ROD_END - ROD * (M.ROD_END_LONG + 11.2), ROD, 22, 11, r + .05)]
    return cad(*solids)


def rod_end():
    c, back = ROD_END, -ROD
    a = KINGPIN
    long, bore = M.ROD_END_LONG, drum(c + back * 52, c + back * 95, M.TIE_ROD_R + .15)
    house = join(turned(c, a, [(-15, 0), (-15, 14.5), (-13.5, 15.5), (-11, 18), (-7, 18.5), (6, 18.5), (9, 17.5), (11, 15.5), (11, 0)]), limb([c + back * 8, c + back * 32, c + back * (long - 8)], [12.5, 9.8, 9.3]), k=8)
    house = cut(house, bore, turned(c, a, [(4, 0), (4, 9), (12, 11), (12, 0)]))
    grip = common(block(c + back * (long - 8.5), (8.5, 11, 11), np.array([back, a, np.cross(back, a)])), lambda p: np.linalg.norm((p - c) - ((p - c) @ back)[:, None] * back, axis=1) - 12.6)      # [m] beside the lock nut
    house = cut(join(house, grip, k=2), bore)
    mesh = surface(house, c - 24 + np.minimum(back * long, 0), c + 24 + np.maximum(back * long, 0), 1.1, 1100)
    stud = lathe(c, a, [(3, 0), (3, 8), (8, 6.5), (13, 6.6), (22, 6.55), (41.5, 5.3), (42, 5), (54, 5), (55, 4), (55, 0)])
    nut = [hexagon(c + a * 41.6, a, 17, 9, 5.05), ring(c + a * 50.7, c + a * 53.5, 7, 5.05)]
    rubber = lathe(c, a, [(11.3, 7), (11.3, 16.5), (13, 22), (15.5, 24), (18.5, 23.4), (21.2, 18), (22.6, 12), (22.6, 7)])                       # [m] wide and flat
    return {"rod": mesh, "knuckle": cad(stud, *nut), "knuckle:rubber": cad(rubber)}


# --- Power steering pump --------------------------------------------------------------------------------------------------------------
PULLEY, PUMP_AXIS = vec(*M.PUMP_PULLEY[0]), unit(vec(*M.PUMP_PULLEY[1]))
SHAFT_END = PULLEY - PUMP_AXIS * M.PUMP_HUB_BACK
HINGE = vec(*M.PUMP_HINGE[0]), vec(*M.PUMP_HINGE[1])


def on_pump(z):
    """The pump's axis at a given z."""
    return PULLEY + PUMP_AXIS * (z - PULLEY[2]) / PUMP_AXIS[2]


def _square_to_shaft():
    side = unit(X - PUMP_AXIS * PUMP_AXIS[0])
    out = np.eye(4)
    out[:3, :3] = np.stack([side, np.cross(PUMP_AXIS, side), PUMP_AXIS], 1)
    out[:3, 3] = vec(*M.PUMP_TURN) - out[:3, :3] @ M.PUMP_TURN
    return out


TANK = _square_to_shaft()
on_tank = lambda x, y, z: TANK[:3, :3] @ (x, y, z) + TANK[:3, 3]
PUMP_FACE = PULLEY + PUMP_AXIS * ((on_tank(300, 620, M.PUMP_FIN[1] + .4) - PULLEY) @ PUMP_AXIS)              # where the shaft comes through the tank's plate
UNION_P, UNION_R = (on_tank(*q, M.PUMP["z"][0] - r) for q, r in zip(M.PUMP_UNIONS, (14, 16)))


def reservoir():
    """The black tank with its upright fin, its cap and the two unions behind."""
    (x0, x1), (y0, y1), (z0, z1) = M.PUMP["x"], M.PUMP["y"], M.PUMP["z"]
    f0, f1, fin_top = M.PUMP_FIN
    cx, cz, cr, c0, c1 = M.PUMP_CAP
    face = [(x0 + 4, y0 + 34), (x0 + 22, y0 + 4), (x0 + 44, y0 - 4), (x1 - 22, y0 + 4), (x1 - 4, y0 + 34), (x1, y0 + 70), (x1 - 6, y1), (x0 + 6, y1), (x0, y0 + 70)]
    tank = sheet((0, 0, (z0 + z1) / 2), X, Y, round_corners(face, 16, 4), -(z1 - z0) / 2, (z1 - z0) / 2, 7)
    fin = sheet((0, 0, (f0 + f1) / 2), X, Y, round_corners([(x0 - 4, y0 + 40), (x0 + 16, y0 - 2), (x1 - 16, y0 - 2), (x1 + 4, y0 + 40), (x1 + 3, y1 - 30), (x1 - 22, fin_top), (x0 + 22, fin_top), (x0 - 4, y1 - 30)], 14, 4), -(f1 - f0) / 2, (f1 - f0) / 2, 1)
    neck = drum((cx, y1 - 14, cz), (cx, c0 + 2, cz), 18.5, 2)
    outlet = [drum((*q, z0 + 10), (*q, z0 - r), w, 1) for q, r, w in zip(M.PUMP_UNIONS, (14, 16), (8.5, 7.2))]
    body = join(tank, fin, neck, *outlet, k=5)
    mesh = surface(body, (x0 - 10, y0 - 12, z0 - 26), (x1 + 10, c0 + 6, f1 + 4), 1.7, 2800)
    knurl = [(r * np.cos(a), r * np.sin(a)) for k in range(24) for a, r in ((k * np.pi / 12, cr), ((k + .5) * np.pi / 12, cr - 1.6))]
    cap = cq.Workplane(cq.Plane(origin=(cx, c0 + 5, cz), xDir=(1, 0, 0), normal=(0, 1, 0))).polyline(knurl).close().extrude(c1 - c0 - 8).union(rod((cx, c1 - 4, cz), (cx, c1, cz), cr - 2.5, 2)).union(rod((cx, c0 + 1, cz), (cx, c0 + 6, cz), cr - 3))
    return (mesh + cad(cap)).moved(TANK)


def pump():
    """The pump itself: its round housing in front of the tank, and the shaft that takes the pulley."""
    front = PUMP_FACE
    house = lathe(front, PUMP_AXIS, [(0, 0), (0, 43), (3, 44), (7, 44), (7, 31), (14, 26.5), (24, 26), (28, 20), (28, 0)])
    end = np.linalg.norm(SHAFT_END - front)
    shaft = rod(front + PUMP_AXIS * 20, SHAFT_END - PUMP_AXIS * .3, 9.3, 1)
    return cad(house, shaft)


ARM_BOLTS = [(-33, 21), (30, 24), (36, -14), (6, -37)]


def pump_arm():
    """The grey casting that carries the pump: hinged on the engine bracket, bolted to the pump's face."""
    a, b = HINGE
    d = unit(b - a)
    f = PUMP_FACE + PUMP_AXIS * 13.6
    n = PUMP_AXIS                                                                   # its face is square to the pump's shaft
    a1 = unit(X - n * n[0])
    a2 = np.cross(n, a1)
    at = lambda x, y, z=0.: f + a1 * x + a2 * y + n * z
    barrel = drum(a + d * 17.5, b - d * 14.5, 11.5, 1.5)                               # between the two ears of the engine's bracket
    ring_ = cut(sheet(f, a1, a2, round_corners([(-46, 34), (-20, 48), (16, 47), (46, 26), (52, -8), (36, -36), (8, -50), (-10, -46), (-8, -30), (20, -28), (32, -8), (28, 16), (6, 28), (-22, 26), (-40, 10)], 9), -6, 6, 2), drum(f - n * 20, f + n * 20, 32.5))
    link = limb([vec(*b) - d * 27, vec(*b) - d * 26 + vec(24, 4, 0), at(-38, 34)], [11, 10, 9])
    web = sheet((0, 0, f[2] - 3), X, Y, round_corners([(214, 640), (232, 668), (276, 668), (300, 652), (286, 636), (262, 640), (236, 630)], 7), -5, 5, 1.5)
    rib = limb([vec(*a) + d * 60, vec(*b) - d * 30 + vec(20, 0, 0)], [8, 9])
    bosses = [drum(at(x, y, -6), at(x, y, 8), 9.5, 1.5) for x, y in ARM_BOLTS]
    body = cut(join(join(barrel, link, web, ring_, k=10), *bosses, k=5), drum(a - d * 20, b + d * 20, 6.4), lambda p: 11.3 - (p - a) @ vec(-.77, .64, 0), lambda p: np.maximum(p[:, 0] - 244, b[2] - 14.5 - p[:, 2]), drum(f - n * 20, f + n * 20, 32.2), lambda p: np.maximum((p - f) @ n + 6.2, np.linalg.norm((p - f) - ((p - f) @ n)[:, None] * n, axis=1) - 46), *(drum(at(x, y, -20), at(x, y, 20), 4.2) for x, y in ARM_BOLTS))
    mesh = surface(body, (200, 548, 1478), (362, 690, 1606), 1.5, 2200)
    return mesh + cad(*(bolt(at(x, y, 8.2), -n, 13, 6, 13.8, 4, 1.8) for x, y in ARM_BOLTS))


def pressure_line():
    """Middle of the steel pipe that brings the pump's pressure to the valve, round the front of the rack."""
    p, m = PORTS[2]
    return smooth([p + m * 15.4, p + m * 28, vec(170, 338, 1318), vec(148, 306, 1318), vec(134, 282, 1332), vec(127, 277, 1354), vec(122, 278.5, 1388), vec(119, 280, 1427), vec(119, 257, 1471), vec(134, 237, 1508), vec(160, 231, 1526), vec(192, 251, 1543), vec(216, 266, 1561)], 9)      # [m] from z 1427 on


def return_line():
    """Middle of the steel pipe that takes the oil back."""
    p, m = PORTS[0]
    return smooth([p + m * 15.4, p + m * 28, vec(174, 338, 1342), vec(157, 308, 1334), vec(147, 283, 1341), vec(140, 277, 1357), vec(137, 279.5, 1388), vec(144, 282, 1437), vec(151, 274, 1464), vec(168, 267, 1484), vec(192, 273, 1476), vec(214, 294, 1455), vec(240, 326, 1447)], 9)          # [m] to x 192


def pressure_hose():
    """The pressure pipe, a crimped sleeve, then hose up to the pump."""
    pipe, (p, m) = pressure_line(), PORTS[2]
    e, d = pipe[-1], unit(vec(25, 19, 18))
    rubber = smooth([e + d * 34, e + d * 58, vec(278, 366, 1591), vec(290, 450, 1562), vec(302, 530, 1492), vec(301, 584, 1452), UNION_P - PUMP_AXIS * 26, UNION_P - PUMP_AXIS * .4], 13)                       # [g]
    sleeve = lathe(e, d, [(-8, 5.1), (-8, 7.5), (0, 8), (3, 10.6), (10, 11), (12, 10), (15, 11), (22, 11.4), (24, 10.4), (27, 11.6), (42, 11.6), (42, 9.4), (0, 5.1)])
    return {"": sweep(pipe, 5., 8) + cad(hexagon(p + m * 15.2, m, 17, 12, 5.05), sleeve), ":rubber": sweep(rubber, 9.2, 9)}


def return_hose():
    """The low-pressure pipe, then hose up to the pump's tank."""
    pipe, (p, m) = return_line(), PORTS[0]
    e, d = pipe[-1], unit(pipe[-1] - pipe[-2])
    rubber = smooth([e - d * 22, e, e + d * 13, *(vec(*v) for v in M.RETURN_HOSE), UNION_R - PUMP_AXIS * 28, UNION_R - PUMP_AXIS * .4], 11)
    clips = cad(ring(e - d * 14, e - d * 6, 10.4, 8.75), ring(UNION_R - PUMP_AXIS * 3, UNION_R - PUMP_AXIS * 11, 10.6, 8.95), hexagon(p + m * 15.2, m, 19, 11, 5.55))
    return {"": sweep(pipe, 5.5, 8) + clips, ":rubber": sweep(rubber, 8.7, 9)}
