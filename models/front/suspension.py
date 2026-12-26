"""Crossmember, arms, ball joints, springs, shock absorbers, stabiliser bar and steering knuckles, for the driver's side.

Each function returns the mesh of one part where it stands on the car. Parts that move in several pieces (a shock absorber,
a ball joint) return a dict of meshes, named after what they move with; see kinematics.py.
"""
import numpy as np

import measurements as M
from shapes import (ball, bar, block, bolt, cad, coil, common, cut, drum, frame, hexagon, join, lathe, limb, mirrored, outline, oval, ring, rod, round_corners, rounded, sheet,
                    smooth, soft_min, surface, sweep, turned, unit, vec)

LOWER, UPPER = vec(*M.LOWER_BALL), vec(*M.UPPER_BALL)
KINGPIN = unit(UPPER - LOWER)
UPPER_EYE, LOWER_EYE = UPPER - 30 * KINGPIN, LOWER + 40 * KINGPIN          # middles of the knuckle's two eyes
TIP, EYE = vec(*M.STRUT_ROD_TIP), vec(*M.STRUT_ROD_EYE)
TIE = unit(EYE - TIP)                                                      # along the strut rod, rearwards
SPRING = vec(*M.SPRING_FOOT), vec(*M.SPRING_HEAD)
SPRING_AXIS = unit(SPRING[1] - SPRING[0])
LINK_LOW, LINK_TOP = (vec(*p) for p in M.LINK)
LINK_AXIS = unit(LINK_TOP - LINK_LOW)
X, Y, Z = np.eye(3)


def along_bar(t):
    """A point on the straight part of the strut rod, t millimetres behind its front end."""
    return TIP + TIE * t


# --- Crossmember ------------------------------------------------------------------------------------------------------
SEAT = sum(M.ROD_WASHERS) / 2                 # where the strut rod's bushes grip the leg, behind the bar's front end
FRONT_MOUNT = vec(0, 276, 1662)               # [d] axis of the mounting bush at the front of the leg, y and z
TOWER_MOUNT = vec(385, 474, 1262)             # [d] middle of the mounting bush on the tower


def crossmember():
    (x0, z0), (x1, z1) = M.LEG_FACE
    slope = (z1 - z0) / (x1 - x0)
    top = np.array(M.LEG_TOP)
    low_line = np.array([(0, 165.), (240, 165), (275, 169), (305, 176), (335, 188), (362, 206), (400, 240)])
    foot, head = SPRING

    def beam(p):
        """The cradle: a box under the sump that sweeps up into the towers."""
        x, y, z = p.T
        low = np.interp(x, low_line[:, 0], low_line[:, 1])
        high = np.interp(x, [0, 160, 250, 300, 340, 420], [M.BEAM_TOP, M.BEAM_TOP, 238, 268, 330, 420])
        front = np.interp(x, [0, 150, 205, 262, 420], [M.BEAM_FRONT, M.BEAM_FRONT, 1398, 1337, 1334])       # it rises to the tower behind the rack's gaiter
        back = np.interp(x, [0, 160, 300, 420], [M.BEAM_BACK, M.BEAM_BACK, 1236, 1222])
        d, e = np.abs(y - (low + high) / 2) - (high - low) / 2, np.abs(z - (front + back) / 2) - (front - back) / 2
        d, e = d + 12, e + 12
        box = np.minimum(np.maximum(d, e), 0) + np.hypot(np.maximum(d, 0), np.maximum(e, 0)) - 12
        return np.maximum(box * .8, x - 352)

    def lip(p):
        """The flange along the lower front edge, turned up at its rim."""
        x, y, z = p.T
        low = np.interp(x, low_line[:, 0], low_line[:, 1])
        edge = np.interp(x, [0, 60, 130, 200, 262, 300, 340], [M.BEAM_LIP, M.BEAM_LIP, 1470, 1518, 1540, 1470, 1392])
        flat = np.maximum(np.abs(y - low - 2.2) - 2.2, np.maximum(z - edge, 1330 - z))
        turned_up = np.maximum(np.abs(z - edge + 2) - 2.2, np.abs(y - low - 7) - 7)
        return np.maximum(np.minimum(flat, turned_up), x - 345) * .8

    # the leg: a face that looks forwards and inwards, an outer wall that the strut rod passes through, a floor and a roof
    n = unit(vec(-slope, 0, 1))                        # out of the face
    face_origin, u = vec(x0, 0, z0), unit(vec(1, 0, slope))
    along = lambda x: (x - x0) * np.hypot(1, slope)
    hole = M.ROD_HOLE
    centre_t = (np.dot(face_origin - TIP, n)) / np.dot(TIE, n)
    centre = along_bar(centre_t)
    c = along(centre[0])
    face_shape = [(along(x), y) for x, y in [(162, 172), (240, 170), (285, 184), (318, 196), (336, 212), (340, 240), (340, 338), *top[::-1], (162, 226)]]
    opening = round_corners([(c - hole * 1.05, centre[1] - hole), (c + hole * 1.0, centre[1] - hole), (c + hole * 1.0, centre[1] + hole), (c - hole * 1.05, centre[1] + hole)], 34, 5)
    slots = [((227, 182), (241, 184)), ((264, 190), (286, 194))]                        # [m] drain slots
    slot = lambda a, b: limb([face_origin + u * along(q[0]) + Y * q[1] for q in (a, b)], [3.4, 3.4], 0)
    face = cut(sheet(face_origin, u, Y, round_corners(face_shape, 8), -4.5, 0), sheet(face_origin, u, Y, opening, -30, 30), *(common(slot(*q), lambda p: np.abs((p - face_origin) @ n) - 9) for q in slots))
    w = M.LEG_OUTER
    wall_shape = [(1506, 268), (1532, 238), (1572, 210), (1612, 198), (1650, 192), (1674, 214), (1682, 250), (1684, 310), (1668, 342), (1584, 330), (1552, 292)]
    seat = along_bar(SEAT)
    wall = cut(sheet((w, 0, 0), Z, Y, round_corners([(z, y) for z, y in wall_shape][::-1], 12), -2.5, 2.5), drum(seat, seat + TIE * 90, 37))
    dish = common(cut(drum(seat - TIE * 3.2, seat + TIE * 3.2, 44, 1.5), drum(seat - TIE * 20, seat + TIE * 20, 11.5)), lambda p: p[:, 0] - w - 1, lambda p: (p - face_origin) @ n + 1)
    collar = common(cut(drum(seat, seat + TIE * 40, 40.5), drum(seat - TIE, seat + TIE * 60, 37)), lambda p: p[:, 0] - w - 1)        # from the seat to the outer wall

    def roof(p):
        x, y, z = p.T
        h = np.interp(x, top[:, 0], top[:, 1])
        outer = (z - z0 - (x - x0) * slope) / np.hypot(1, slope)
        return np.maximum.reduce([np.abs(y - h + 2.5) - 2.5, outer, x - 340, 160 - x, -outer - 46]) * .8

    # a saddle on each side: the rack lies in it on rubber, held down by a clamp
    ry, rz = M.RACK
    xa, xb = (v - M.RACK_CLAMP for v in M.SADDLES)
    saddle = join(sheet((M.RACK_CLAMP, SADDLE, 0), X, -Z, round_corners([(xa, -rz - 69), (xb, -rz - 69), (xb, -rz + 69), (xa, -rz + 69)], 12), -4, 0),
                  cut(drum((M.RACK_CLAMP + xa, ry, rz), (M.RACK_CLAMP + xb, ry, rz), 36.5), lambda p: SADDLE - p[:, 1]), k=6)
    leg = join(face, wall, dish, collar, roof, k=6)

    # the tower: a cup over the spring between two webs, the shock absorber's eye in the box above it
    sr = M.SPRING_OD / 2 + 1.6
    cup = turned(head, SPRING_AXIS, [(-34, sr), (-34, sr + 2.8), (7, sr + 2.8), (17, sr - 9), (17, 30), (13, 30), (13, sr - 12), (3, sr)])
    m, h = TOWER_MOUNT, M.HUB[2] - 2
    webs = []
    half = lambda x: np.interp(x, [470, 598], [M.TOWER_HALF - 4, 48])                 # [d] the bracket narrows a little towards its end
    for s in (1, -1):
        low_web = sheet((0, 0, h + s * 40), X, Y, round_corners([(296, 206), (352, 206), (394, 300), (398, 372), (430, 424), (430, 446), (350, 446), (330, 380), (308, 300)], 10), -2.2, 2.2)
        z = h + s * (M.TOWER_HALF - 4)
        high_web = common(sheet((0, 0, z - s * 7), X, Y, round_corners([(350, 424), (455, 428), (552, 514), (599, 548), (591, 570), (552, 556), (470, 512), (352, 505)], 12), -12, 12), lambda p, s=s: np.abs((p[:, 2] - h) * s - half(p[:, 0])) - 2.2)
        webs += [low_web, cut(high_web, drum((505, 494, z - 9), (505, 494, z + 9), 11))]
    back_wall = join(sheet((0, 0, h), X, Y, round_corners([(312, 250), (324, 250), (346, 380), (346, 440), (334, 440), (334, 385)], 4), -40, 40), sheet((0, 0, h), X, Y, [(346, 426), (352, 426), (352, 505), (346, 505)], -62, 62))
    bx, _, btop = M.BUMP_STOP
    bracket = join(common(sheet((0, 0, h), X, Y, [(400, 507), (470, 507), (553, 551), (591, 564), (589, 569), (551, 556), (469, 512), (400, 512)], -62, 62), lambda p: np.abs(p[:, 2] - h) - half(p[:, 0])),      # its roof
                   turned((bx, btop, h), Y, [(0, 0), (0, 21), (24, 23), (24, 0)]), k=10)                                                # carries the bump stop
    ears = [cut(sheet((x, 0, 0), Z, Y, round_corners([(m[2] - 29, 440), (m[2] - 25, 494), (m[2] + 25, 494), (m[2] + 29, 440)][::-1], 9), -2.2, 2.2),
                drum((x - 9, m[1], m[2]), (x + 9, m[1], m[2]), 8.2)) for x in (m[0] - 41, m[0] + 41)]
    shelf = sheet((0, 446, 0), X, -Z, [(342, -h + 62), (412, -h + 62), (412, -h - 62), (342, -h - 62)], -2.2, 2.2)
    boss = drum((M.UPPER_PIVOT[0], M.UPPER_PIVOT[1], h - M.TOWER_HALF - 1), (M.UPPER_PIVOT[0], M.UPPER_PIVOT[1], h + M.TOWER_HALF + 1), 14)
    shock_top = vec(*M.SHOCK_EYE_TOP)
    tower = join(cup, back_wall, bracket, *webs, *ears, shelf, boss, k=6)

    # the pocket that holds the lower arm's inner end: a wall behind and one in front, with a rim that curves up round the arm
    q = vec(*M.LOWER_PIVOT)
    cheek = round_corners([(262, 168), (300, 172), (332, 180), (352, 198), (360, 222), (352, 262), (300, 268), (262, 262)], 12)
    cheeks = [sheet((0, 0, z), X, Y, cheek, -2.5, 2.5) for z in (q[2] + 43, q[2] - 43)]
    line = smooth([(250, 166, 0), (290, 169, 0), (325, 176, 0), (350, 192, 0), (362, 216, 0), (362, 236, 0)], 8)[:, :2]

    def rim(p):
        d = np.full(len(p), 1e9)
        for a, b in zip(line, line[1:]):
            t = np.clip((p[:, :2] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            d = np.minimum(d, np.linalg.norm(p[:, :2] - a - t[:, None] * (b - a), axis=1))
        return np.maximum(d - 2.3, np.abs(p[:, 2] - q[2] - 26) - 72)

    whole = join(join(beam, leg, tower, saddle, k=8), lip, rim, mount_box(), *cheeks, k=5)

    arm_room = join(sheet((0, 0, q[2]), X, Y, round_corners([(290, 172), (330, 178), (420, 178), (420, 262), (330, 262), (296, 240)], 12), -40.7, 40.7),
                    drum((q[0], q[1], q[2]), (q[0], q[1], q[2] + 200), 27))       # the socket for its bolt comes in from the front
    inner_end = lambda p: np.maximum(np.hypot(p[:, 0] - q[0], p[:, 1] - q[1]) - 27, np.abs(p[:, 2] - q[2]) - 40.7)
    arm_room = join(arm_room, inner_end, block((372, 196, 1326), (34, 14, 14)))
    cavity = lambda p: beam(p) + 4                                                # the cradle is hollow
    tools = [arm_room, cavity, drum(head + SPRING_AXIS * .4, head - SPRING_AXIS * 230, sr),                       # the spring's room, the shock absorber's, the bush's and its bolt's
             drum(shock_top - Z * 31, shock_top + Z * 31, 19), drum(shock_top, vec(*M.SHOCK_EYE_LOW), 26.5), drum(m - X * 38.7, m + X * 38.7, 21), drum(m + X * 43.3, m + X * 70, 15), drum(m - X * 43.3, m - X * 70, 15), drum(m - X * 70, m + X * 70, 8.2),
             drum(q - Z * 45.6, q - Z * 90, 15),                                                                 # to reach the nut behind
             drum(q - Z * 70, q + Z * 60, 7.3),                                                                  # lower arm's bolt
             drum((M.UPPER_PIVOT[0], M.UPPER_PIVOT[1], h - 80), (M.UPPER_PIVOT[0], M.UPPER_PIVOT[1], h + 80), 8.4),
             drum(shock_top - Z * 80, shock_top + Z * 80, 6.7),
             drum((w - 9, *FRONT_MOUNT[1:]), (w + 9, *FRONT_MOUNT[1:]), 8),
             drum(seat - TIE * 20, seat + TIE * 20, 11.5),
             drum((bx, btop - 9, h), (bx, btop + 60, h), 5.4)]
    tools += [drum((M.RACK_CLAMP, SADDLE - 20, z), (M.RACK_CLAMP, SADDLE + 20, z), 6.2) for z in RACK_BOLTS_Z] + [drum((M.RACK_CLAMP, SADDLE - 14, z), (M.RACK_CLAMP, SADDLE - 4, z), 12) for z in RACK_BOLTS_Z] + [drum((M.RACK_CLAMP, SADDLE - 38, z), (M.RACK_CLAMP, SADDLE - 4, z), 6.6) for z in RACK_BOLTS_Z]
    tools += [drum((M.RACK_CLAMP - 60, ry, rz), (M.RACK_CLAMP + 60, ry, rz), 33.4), drum((0, ry, rz), (270, ry, rz), 28), block((M.RACK_CLAMP, SADDLE + 15.3, rz), (21, 15, 74)), drum((234, ry, rz), (275, ry, rz), 32.5), drum((262, ry, rz), (425, ry, rz), M.GAITER_R + 3),
              drum(PINION - PINION_AXIS * 24, PINION + PINION_AXIS * 60, 27)]              # room for the rack, its gaiters and its pinion
    solid = cut(whole, *tools)
    mesh = surface(lambda p: solid(np.column_stack([np.abs(p[:, 0]), p[:, 1:]])), (0, 155, 1200), (622, 582, 1700), 2.2, 16800, mirror=True)
    return mesh


RACK_BOLTS_Z = (M.RACK[1] - 55, M.RACK[1] + 55)                                # [m] the driver's front one
SADDLE = M.RACK[0] - 10                       # [m] height of the flat edges of the saddles, from the bolt's head
_u = np.cos(np.radians(M.WHEEL_TILT))
COLUMN = unit(vec(-np.sin(np.radians(M.WHEEL_YAW)) * _u, -np.sin(np.radians(M.WHEEL_TILT)), _u))          # down the steering column
COLUMN_END = vec(*M.WHEEL_CENTRE) + COLUMN * M.COLUMN_LENGTH                                              # its joint in the engine bay
PINION_AXIS = unit(COLUMN_END - vec(M.PINION_X, *M.RACK))                                                 # up towards that joint
PINION = vec(M.PINION_X, *M.RACK) - unit(np.cross(X, PINION_AXIS)) * -M.PINION_OFFSET


MOUNT = vec(*M.MOUNT)
_a = np.radians(M.MOUNT_LEAN)
MOUNT_IN, MOUNT_UP = vec(-np.cos(_a), np.sin(_a), 0), vec(np.sin(_a), np.cos(_a), 0)       # the rubber's axis towards the engine, and up along the plate that carries it


def mount_box():
    """The open box between tower and engine: its inner wall has the slot for the rubber's stud."""
    z0 = MOUNT[2]
    at = lambda s, z: MOUNT + MOUNT_UP * s + Z * (z - z0)
    inner = sheet(MOUNT, Z, MOUNT_UP, round_corners([(-45, -18), (-30, -34), (24, -34), (48, -20), (48, 60), (-45, 60)], 7), 0, 4)
    inner = cut(inner, bar(at(0, z0) + MOUNT_IN * 2, at(36, z0) + MOUNT_IN * 2, 5.8))                 # [m] slot
    corners = [at(-18, 1398), at(60, 1398), at(60, 1398) + vec(94, 6, -68), at(-18, 1398) + vec(70, -40, -68)]
    u = unit(corners[1] - corners[0])
    n = unit(np.cross(corners[2] - corners[0], u))
    v = np.cross(n, u)
    front = sheet(corners[0], u, v, [((c - corners[0]) @ u, (c - corners[0]) @ v) for c in corners], -2, 2)
    back = sheet((0, 0, 1305), X, Y, [(253, 362), (291, 433), (344, 440), (330, 385), (316, 330)], -2, 2)
    return join(inner, front, back, k=5)


def engine_mount():
    """Rubber between two steel discs, a stud on each: one through the crossmember's plate, one through the bracket."""
    r, long, s = M.MOUNT_R, M.MOUNT_LENGTH, M.MOUNT_STUD
    o, d = MOUNT + MOUNT_IN * 4.2, MOUNT_IN
    rubber = lathe(o, d, [(2.2, 0), (2.4, r - 1.5), (5, r + .5), (long / 2, r + 2.5), (long - 5, r + .5), (long - 2.8, r - 1.5), (long - 2.6, 0)])
    end = o + d * (long - .4)
    out = [rod(o, o + d * 2.2, r), rod(end - d * 2.2, end, r), rod(o, o - d * 16, s, 1), rod(end, end + d * 20, s, 1)]
    out += [ring(MOUNT - d * 2.2, MOUNT - d * .1, 10.5, s + .1), hexagon(MOUNT - d * 2.2, -d, 17, 8, s + .05)]
    out += [ring(end + d * 4.7, end + d * 6.8, 10.5, s + .1), hexagon(end + d * 6.8, d, 17, 8, s + .05)]
    return {"": cad(*out), ":rubber": cad(rubber)}


def bracket(face, rear, front, flanges, bolts, room=(45, -43)):
    """A pressing with the plate for the rubber and two legs, each ending in a flange on the engine block.

    Given for the driver's side: face holds the offsets of the block's faces, rear and front the y and z of the legs' inner ends
    (lower, upper). room cuts the plate's lower front corner off, between these two places along and up the plate.
    """
    d = MOUNT_IN
    o = MOUNT + d * (4.2 + M.MOUNT_LENGTH)
    end = cut(sheet(o, Z, MOUNT_UP, round_corners([(-51, -43), *([(45, -43)] if room[0] > 40 else [(room[0], -43), (45, room[1])]), (45, 45), (-51, 45)], 6), 0, 4), drum(o - d * 9, o + d * 9, 5.6))
    skin = lambda p, offset: p[:, 0] - M.BLOCK_LEAN[0] * p[:, 1] - M.BLOCK_LEAN[1] * p[:, 2] - offset      # distance from the block's face
    outer = lambda s: o + d * 2 + MOUNT_UP * s
    low, high = outer(-43), outer(45)
    fields = [end]
    for k, (z_out, ((y0, z1), (y1, _))) in enumerate(((o[2] - 49, rear), (o[2] + 43, front))):
        x0 = face[k] + M.BLOCK_LEAN[0] * y0 + M.BLOCK_LEAN[1] * z1 + 2
        start = outer(room[1]) if k else low
        edge = outline([(x0, y0), (start[0], start[1]), (high[0], high[1]), (x0, y1)])

        def leg(p, z_out=z_out, z1=z1, x0=x0, edge=edge):
            far = low[0] + (p[:, 1] - low[1]) * (high[0] - low[0]) / (high[1] - low[1])
            t = np.clip((far - p[:, 0]) / (far - x0), 0, 1)
            z = z_out + (z1 - z_out) * t
            return np.maximum((np.abs(p[:, 2] - z) - 2) * .9, edge(p[:, :2]) * .9)
        y_a, y_b, z_a, z_b = flanges[k]
        foot = sheet((0, 0, 0), Z, Y, round_corners([(z_a, y_a), (z_b, y_a), (z_b, y_b), (z_a, y_b)], 8), -400, 400)
        fields += [leg, common(foot, lambda p, k=k: np.abs(skin(p, face[k]) - 2.2) - 2)]
    solid = common(join(*fields, k=6), lambda p: .2 - np.where(p[:, 2] < o[2] - 8, skin(p, face[0]), skin(p, face[1])))
    n = unit(vec(1, -M.BLOCK_LEAN[0], -M.BLOCK_LEAN[1]))
    screws, holes = [], []
    for k, y, z in bolts:
        seat = vec(face[k] + M.BLOCK_LEAN[0] * y + M.BLOCK_LEAN[1] * z, y, z)
        holes.append(drum(seat - n * 20, seat + n * 20, 5.4))
        screws.append(bolt(seat + n * 4.3, -n, 17, 7, 3.9, 5, 2))                                      # the block is drawn without threaded holes, so its bolts end at the face
    mesh = surface(cut(solid, *holes), (92, 340, 1225), (262, 470, 1412), 1.5, 1900)
    return mesh + cad(*screws)


def bracket_left():
    b, w = M.BLOCK_LEFT_BOX, M.BLOCK_LEFT_WALL
    return bracket((w, b), ((390., 1281.), (440., 1281.)), ((408., 1390.), (436., 1390.)), ((388, 440, 1248, 1283), (390, 436, 1348, 1392)), ((0, 402, 1264), (0, 427, 1264), (1, 413, 1364)), (2, 8))       # [g] the fuel line to the pump passes under its front leg


def bracket_right():
    f, (r0, r1, f0, f1) = -M.BLOCK_RIGHT, M.BRACKET_REACH
    lean = M.BLOCK_LEAN
    M.BLOCK_LEAN = tuple(-v for v in lean)                                                              # worked out in the mirror, as if on the driver's side
    try:
        (y1, z1), (y2, z2) = M.BLOCK_BOSSES
        out = bracket((f, f), (r0, r1), (f0, f1), ((398, 458, z1 - 13, 1279), (400, 446, z2 - 13, 1355)), ((0, y1, z1), (1, y2, z2)))
    finally:
        M.BLOCK_LEAN = lean
    return mirrored(out)


def tow_eye():
    """The ring welded to the leg on the passenger's side; given in the car's own place."""
    c, half = vec(-320, 230, 1666), vec(12, 38, 0)                                  # [m]
    a = np.linspace(0, 2 * np.pi, 37)
    lean = vec(0, 0, .12)
    return sweep([c + X * half[0] * np.sign(np.cos(k)) * abs(np.cos(k)) ** .8 + (Y + lean) * half[1] * np.sin(k) for k in a[:-1]] + [c + X * half[0]], 5., 9) + cad(rod((-341, 205, 1662), (-331, 205, 1664), 5))


# --- Mountings of the crossmember -----------------------------------------------------------------------------------------
def mounting(centre, length=75.4):
    """Rubber bush on a steel tube, with its bolt, washers and nut. The bolt lies across the car."""
    c, half = np.asarray(centre, float), length / 2
    bush = lathe(c - X * half, X, [(0, 6.4), (0, 17), (4, 17.5), (9, 13.5), (length / 2, 15.5), (length - 9, 13.5), (length - 4, 17.5), (length, 17), (length, 6.4)])
    a, b = c - X * (half + 5.9), c + X * (half + 5.9)
    pin = rod(a - X * 16, b + X * .1, 6, 1).union(hexagon(b + X * 3, X, 19, 8)).union(ring(b, b + X * 3, 13, 5.9)).union(ring(a - X * 3, a, 13, 6.2)).union(hexagon(a - X * 3, -X, 19, 10))
    return {"": cad(pin), ":rubber": cad(bush)}


def tower_mounting():
    return mounting(TOWER_MOUNT)


def leg_mounting():
    c = vec(M.LEG_OUTER + 2.7 + 32, *FRONT_MOUNT[1:])
    length = 63.
    bush = lathe(c - X * length / 2, X, [(0, 6.4), (0, 17), (4, 17.5), (9, 13.5), (length / 2, 15.5), (length - 9, 13.5), (length - 4, 17.5), (length, 17), (length, 6.4)])
    a, b = c - X * (length / 2 + 6), c + X * (length / 2 + .2)
    pin = rod(a, b + X * 17, 6, 1).union(hexagon(a - X * 3, -X, 19, 8)).union(ring(a - X * 3, a, 13, 5.9)).union(ring(b, b + X * 3, 13, 6.2)).union(hexagon(b + X * 3, X, 19, 10))
    return {"": cad(pin), ":rubber": cad(bush)}


# --- Lower arm ------------------------------------------------------------------------------------------------------------
def lower_arm():
    """One pressing, open below: a channel from the bush to the ball joint with a skirt round its edge and a collar inside the spring."""
    a, b = vec(*M.LOWER_PIVOT), LOWER
    s, d = SPRING[0], SPRING_AXIS
    at = lambda *rows: (lambda x, table=np.array(rows, float): [np.interp(x, table[:, 0], column) for column in table[:, 1:].T])
    channel = at((323, 1314, 1250, 222), (370, 1316, 1248, 221), (410, 1322, 1242, 212), (440, 1330, 1236, 203), (520, 1342, 1238, 190), (537, 1341, 1240, 184), (553, 1339, 1242, FLOOR), (592, 1340, 1246, FLOOR), (605, 1354, 1248, FLOOR), (630, 1352, 1254, FLOOR), (660, 1336, 1276, FLOOR))
    # [m] front and rear edge of the skirt, its top and its bottom
    skirt = at((323, 1318, 1250, 190, 183), (350, 1328, 1244, 190, 177), (390, 1340, 1236, 184, 166), (430, 1350, 1228, 178, 158), (470, 1360, 1225, 172, 152), (505, 1365, 1224, 169, 146), (545, 1366, 1232, 164, 140),
               (575, 1364, 1240, 163, 143), (592, 1362, 1245, 164, 147), (606, 1360, 1248, 173, 150), (625, 1356, 1253, 174, 155), (660, 1336, 1276, 174, 163))

    def solid(p):
        x, y, z = p.T
        (f, g, up), (f2, g2, up2, _) = channel(x), skirt(x)
        nose = np.where(x > 630, np.hypot(np.maximum(x - 630, 0), np.maximum(np.abs(z - 1302) - 8, 0)) - 25, -99)
        one = np.maximum(np.abs(z - (f + g) / 2) - (f - g) / 2 - np.clip((up - y) * .10 - 1.5, -1.5, 5), nose)
        two = np.maximum(np.abs(z - (f2 + g2) / 2) - (f2 - g2) / 2, nose)
        q = p - s
        h = q @ d
        seat = rounded(np.sqrt(np.maximum((q * q).sum(1) - h * h, 0)) - M.SPRING_OD / 2 - 3.5, h - .2, 4)
        all_ = soft_min(soft_min(rounded(one, y - up, 6), rounded(two, y - up2, 3), 8), seat, 8)
        room = np.maximum(np.sqrt(np.maximum((q * q).sum(1) - h * h, 0)) - M.SPRING_OD / 2 - 2, -h + .1)               # the coil lies in a flat seat
        lug = np.minimum(bar(LUG_BOLTS[0] + Y * 14, LUG_BOLTS[1] + Y * 14, 23)(p), bar(LUG_BOLTS[0] + Y * 14, EYE, 25)(p))        # and the strut rod's lug lies flat on the arm's floor
        return np.maximum.reduce([all_, -room, -np.maximum(lug, FLOOR - y)])

    def pressing(p):
        d = solid(p)
        return np.maximum.reduce([d, -d - 3.6, skirt(p[:, 0])[3] - p[:, 1], 332 - p[:, 0]]) * .9

    inside = M.SPRING_OD / 2 - M.SPRING_WIRE - 4.6                                   # [w] the collar fits inside the coil
    foot = vec(*M.SHOCK_EYE_LOW)
    collar = turned(s, d, [(-27, inside - 3.4), (-27, inside), (13, inside), (19, inside - 2), (19, inside - 5), (13, inside - 3.4)])
    ledge = common(turned(s, d, [(-27, 0), (-27, inside), (-23.4, inside), (-23.4, 0)]), lambda p: 31 - np.abs(p[:, 2] - s[2]))      # the shock absorber's cross bar is held here
    eye = drum(a - Z * 37, a + Z * 37, 20.5, 2)
    body = cut(pressing, drum(s - d * 26, s + d * 40, inside - 1.5), drum(LOWER - Y * 6, LOWER + Y * 40, 26.5))
    body = join(body, collar, ledge, k=4)
    body = join(body, common(join(eye, limb([a + X * 8, a + X * 30], [19.5, 15]), k=8), lambda p: np.abs(p[:, 2] - a[2]) - 37), k=5)
    tools = [drum(a - Z * 60, a + Z * 60, 6.2)] + [drum(q - Y * 9, q + Y * 9, 6.3) for q in LUG_BOLTS] + [drum(q - Y * 9, q + Y * 9, 5.3) for q in JOINT_BOLTS]
    tools += [drum(foot + Z * k * 38.5 - Y * 6, foot + Z * k * 38.5 + Y * 30, 4.3) for k in (1, -1)]
    tools += [sheet((LOWER[0], FLOOR - 3.7, LOWER[2]), X, -Z, [(x, -z) for x, z in round_corners(JOINT_PLATE, 9, 3)], -40, 0),                      # the ball joint's plate lies flat against it
              drum(LINK_LOW - LINK_AXIS * 4, LINK_LOW + LINK_AXIS * 40, 18.5)]
    mesh = surface(cut(body, *tools), (298, 130, 1205), (668, 246, 1382), 1.5, 4000)
    pin = bolt(a + Z * 48.6, -Z, 19, 8, 105, 6, 2.5).union(hexagon(a - Z * 45.6, -Z, 19, 12, 6.1))
    sleeve = ring(a - Z * 39, a + Z * 39, 9.5, 6.3)
    return {"lower-arm": mesh, "fixed": cad(pin, sleeve)}


FLOOR = 178.                                                                      # [m] top of the arm's flat end, from the bolt heads on it
LUG_BOLTS = [vec(572, FLOOR, 1316), vec(572, FLOOR, 1284)]                          # [w] FO026: the strut rod and the ball joint's plate share these two
JOINT_BOLTS = [vec(619, FLOOR, 1344), vec(619, FLOOR, 1264)]                        # [m] the front one; two smaller bolts beside the ball
JOINT_PLATE = [(-68, 30), (-34, 34), (-18, 53), (10, 53), (27, 22), (27, -20), (10, -45), (-18, -45), (-34, -32), (-68, -30)]    # [w] TRC11704, round the ball: x, z


# --- Upper arm ------------------------------------------------------------------------------------------------------------
PLATE_UP = unit(vec(-.333, 1, 0))                                                 # the ball joint's plate leans in
PLATE = UPPER + vec(0, 21, 0)                                                     # its underside, over the ball
PLATE_BOLTS = [PLATE + vec(dx, dx * .333, dz) for dx, dz in ((-45, 25), (-49, -23), (39, -26))]      # [m] three bolts


def upper_arm():
    px, py, pz = M.UPPER_PIVOT
    # seen from above: the outer edge and the window between the legs
    edge = [(362, 100), (430, 102), (485, 99), (530, 91), (568, 78), (600, 60), (626, 40), (644, 20), (651, 5)]
    outer = outline(round_corners([(x, z) for x, z in edge] + [(x, -z) for x, z in edge[::-1]], 40, 4))
    window = outline(round_corners([(340, 75), (440, 74), (500, 66), (533, 47), (545, 26), (545, -26), (533, -47), (500, -66), (440, -74), (340, -75)], 16, 4))
    slope = -PLATE_UP[0] / PLATE_UP[1]
    plate = lambda x: PLATE[1] + 4.6 + (x - PLATE[0]) * slope                      # top of the sheet, which lies on the ball joint's flange
    height = lambda x: np.interp(x, [360, 450, 512, 547, 670], [py + 5, py + 4, py + 2, plate(547), plate(670)])
    deep = lambda x: np.interp(x, [360, 450, 505, 540, 600, 660], [22, 24, 21, 13.5, 12, 9])

    def pressed(p):
        q = p[:, [0, 2]] - (0, pz)
        flat, h = np.maximum(outer(q), -window(q)), height(p[:, 0])
        top = np.maximum(flat, np.abs(p[:, 1] - h + 2) - 2)
        wall = np.maximum.reduce([np.abs(flat + 2) - 2, p[:, 1] - h, h - deep(p[:, 0]) - p[:, 1]])
        return np.minimum(top, wall) * .93

    eyes = [drum((px, py, pz + s * 72), (px, py, pz + s * 98), 21, 1.5) for s in (1, -1)]
    body = cut(join(pressed, *eyes, k=7), sheet(PLATE, (1, 0, 0) - PLATE_UP * PLATE_UP[0], -Z, round_corners([(-58, -52), (62, -52), (62, 40), (-58, 40)], 12), -30, .2))
    tools = [drum(PLATE - PLATE_UP * 30, PLATE + PLATE_UP * 40, 20.5)] + [drum(q - PLATE_UP * 20, q + PLATE_UP * 30, 5) for q in PLATE_BOLTS]
    tools += [drum((px, py, pz + s * 60), (px, py, pz + s * 110), 7.2) for s in (1, -1)]
    mesh = surface(cut(body, *tools), (352, 372, 1178), (672, 452, 1396), 1.5, 3600)
    rear, front = vec(px, py, pz - 103), vec(px, py, pz + 103)
    bushes = [lathe((px, py, pz + s * 71.5), Z * s, [(0, 7.2), (0, 12), (3, 17.5), (26.6, 18), (26.6, 24.5), (28.4, 24.5), (28.4, 11), (28.4, 7.2)]) for s in (1, -1)]
    pin = bolt(rear, Z, 22, 9, 227, 7, 0).union(ring(rear, rear + Z * 3, 15, 7.1)).union(ring(front - Z * 3, front, 15, 7.1))
    nut = [hexagon(front, Z, 22, 11, 7.05), ring(front + Z * 11.1, front + Z * 17, 9.6, 7.05)]
    return {"upper-arm": mesh + cad(*bushes), "fixed": cad(pin, *nut)}


# --- Ball joints ------------------------------------------------------------------------------------------------------------
def tapered_stud(at, axis, taper_end, thread_end, thread, flats, nut_height):
    """Stud with its castle nut: a ball, a taper through the knuckle's eye, a thread."""
    a = unit(axis)
    stud = lathe(at, a, [(-9, 0), (-9, 4), (-6, 7.5), (0, 9.8), (6, 7.9), (12, 7), (19, 8.4), (taper_end, thread + .9), (taper_end + .5, thread), (thread_end - 1.5, thread), (thread_end, thread - 1.5), (thread_end, 0)])
    seat = np.asarray(at) + a * (taper_end + .6)
    return cad(stud, hexagon(seat, a, flats, nut_height * .65, thread + .05), ring(seat + a * nut_height * .66, seat + a * nut_height, flats * .43, thread + .05))


def boot(at, axis, near, far, wide, narrow):
    a = unit(axis)
    return cad(lathe(at, a, [(near, narrow + 1), (near, wide - 1), (near + 2, wide), (near + (far - near) * .45, wide + 1), (far - 5, narrow + 4.5), (far - 3.5, narrow + 5), (far, narrow + 5), (far, narrow)]))


def upper_ball_joint():
    house = lathe(PLATE, -PLATE_UP, [(-12, 0), (-12, 12), (-9, 16), (0, 16.5), (0, 19.5), (14, 19.5), (17, 18), (17, 11.5), (14, 11), (8, 11), (4, 10.4), (-6, 9.9), (-10, 5), (-10, 0)])
    u = unit(np.cross(PLATE_UP, Z))
    u = u if u[0] > 0 else -u
    points = [((q - PLATE) @ u, (q - PLATE) @ Z) for q in PLATE_BOLTS]
    c = np.array(points)
    shape = round_corners([tuple(c[0] + (-9, 11)), tuple(c[2] + (9, 10)), tuple(c[2] + (9, -9)), tuple(c[1] + (-9, -11))], 9, 3)
    flange = plate_solid(PLATE, u, Z, shape, 5).cut(rod(PLATE - PLATE_UP * 20, PLATE + PLATE_UP * 20, 19.4))
    solids = [house.union(flange)]
    for q in PLATE_BOLTS:
        solids += [bolt(q - PLATE_UP * 5, PLATE_UP, 13, 6, 17, 4), hexagon(q + PLATE_UP * 5, PLATE_UP, 13, 6.5, 4.05)]
    return {"upper-arm": cad(*solids), "knuckle": tapered_stud(UPPER, -KINGPIN, 43, 64, 6, 19, 14), "boot": boot(UPPER, -KINGPIN, 8, 17.5, 19, 7.6)}


def plate_solid(origin, u, v, points, thickness):
    """A flat plate from origin down along -(u x v or its opposite), whichever hangs under the arm."""
    import cadquery as cq
    n = np.cross(u, v)
    down = n if n[1] < 0 else -n
    work = cq.Workplane(cq.Plane(origin=tuple(origin), xDir=tuple(u), normal=tuple(down)))
    flip = 1 if np.dot(np.cross(down, u), v) > 0 else -1
    return work.polyline([(float(a), float(b * flip)) for a, b in points]).close().extrude(float(thickness))


def lower_ball_joint():
    """The ball in a cup on a plate, bolted up under the arm."""
    import cadquery as cq
    top = FLOOR - 3.8 - LOWER[1]                                                       # of the plate, against the arm
    house = lathe(LOWER, Y, [(-11, 0), (-11, 15), (-8, 19), (top - 8, 20), (top - 8, 24.6), (top + 7, 24.6), (top + 9, 23), (top + 9, 12.5), (8, 12), (4, 10.4), (-6, 9.9), (-9.6, 5), (-9.6, 0)])
    holes = [(q - LOWER) for q in (*LUG_BOLTS, *JOINT_BOLTS)]
    shape = round_corners(JOINT_PLATE, 9, 3)
    work = cq.Workplane(cq.Plane(origin=(LOWER[0], LOWER[1] + top, LOWER[2]), xDir=(1, 0, 0), normal=(0, -1, 0)))
    plate = work.polyline([(float(x), float(z)) for x, z in shape]).close().extrude(8).cut(rod(LOWER - Y * 30, LOWER + Y * 30, 24.5))
    for q in holes[:2]:
        plate = plate.cut(rod(LOWER + q - Y * 40, LOWER + q + Y * 20, 6.3))
    for q in holes[2:]:
        plate = plate.cut(rod(LOWER + q - Y * 40, LOWER + q + Y * 20, 5.3))
    solids = [house.union(plate)]
    for q in JOINT_BOLTS:
        solids += [bolt(q + Y * .2, -Y, 17, 7, 25, 5, 0), hexagon((q[0], LOWER[1] + top - 8.2, q[2]), -Y, 17, 8, 5.05)]
    return {"lower-arm": cad(*solids), "knuckle": tapered_stud(LOWER, KINGPIN, 51.5, 73, 6, 19, 14), "boot": boot(LOWER, KINGPIN, 13.4, 28, 18.5, 7.6)}


# --- Strut rod ------------------------------------------------------------------------------------------------------------------
ROD_EYE = 7.5                                                                      # [1] half its thickness


def strut_rod():
    path = [along_bar(t) for t in (0, 60, 130, 200)] + [vec(*q) for q in ((452, 221, 1474), (474, 203, 1454), (490, 186, 1438), (514, 181, 1416), (540, 184, 1393), (549, 185.4, 1385))]      # [m]
    curve = smooth(path, 6)
    shank = sweep(curve, 9., 10)
    up = LINK_AXIS
    eye = drum(EYE - up * ROD_EYE, EYE + up * ROD_EYE, 22, 2)
    base = lambda p: FLOOR + .5 - p[:, 1]
    lug = common(limb([EYE + vec(-4, -4, -12), LUG_BOLTS[0] + Y * 5, LUG_BOLTS[1] + Y * 5], [14, 14, 14], 6), lambda p: np.abs(p[:, 1] - FLOOR - 5.5) - 5)
    neck = limb([vec(540, 184, 1393), EYE + vec(-10, -2, 10)], [9.2, 14])
    tools = [drum(EYE - up * 30, EYE + up * 30, 11.6), drum(EYE + up * (ROD_EYE + .2), EYE + up * 40, 19), drum(EYE - up * (ROD_EYE + .2), EYE - up * 40, 19)] + [drum(q - Y * 30, q + Y * 30, 6.2) for q in LUG_BOLTS]
    forging = surface(cut(common(join(eye, lug, neck, k=8), lambda p: np.where(p[:, 2] < EYE[2] - 15, base(p), -9.)), *tools), (520, 160, 1262), (612, 222, 1405), 1.3, 1300)
    solids = []
    for q in LUG_BOLTS:
        solids += [bolt((q[0], FLOOR + 10.7, q[2]), -Y, 19, 8, 38, 6, 0), hexagon((q[0], FLOOR - 12.2, q[2]), -Y, 19, 11, 6.05)]
    # at the front: retainers, rubber insulators on both sides of the leg, spacer and nuts
    front, rear = M.ROD_WASHERS
    at = lambda a, b, r, q, c=1.: ring(along_bar(a), along_bar(b), r, q, c)
    cup = lambda t, d: lathe(along_bar(t), TIE * d, [(0, 9.4), (0, 27), (3.5, 29), (5.5, 28), (3, 25.5), (3, 9.4)])
    cushions = [at(front + 3.4, SEAT - 3.8, 23.5, 10.5, 4), at(SEAT + 3.8, rear - 3.4, 23.5, 10.5, 4)]
    solids += [cup(front, 1), cup(rear, -1),
               hexagon(along_bar(front - .2), -TIE, 27, 15, 9.05), hexagon(along_bar(rear + .2), TIE, 27, 10, 9.05)]
    return {"lower-arm": shank + forging + cad(*solids), "lower-arm:rubber": cad(*cushions)}


# --- Spring and shock absorber ----------------------------------------------------------------------------------------------------
def spring():
    foot, head = SPRING
    return coil(foot + SPRING_AXIS * .3, head + SPRING_AXIS * 1.5, (M.SPRING_OD - M.SPRING_WIRE) / 2, M.SPRING_WIRE, M.SPRING_TURNS, sides=8, steps=18, start=1.13)


def shock_absorber():
    top, low = vec(*M.SHOCK_EYE_TOP), vec(*M.SHOCK_EYE_LOW)
    d = unit(low - top)
    length = np.linalg.norm(low - top)
    r, c = M.SHOCK_TUBE, M.SHOCK_COVER
    cover = lathe(top, d, [(12, 0), (12, 11), (17, 13), (21, c - 4), (25, c), (132, c), (132, c - 1.5), (27, c - 1.5), (23, 6), (length - 45, 6), (length - 45, 0)])
    head = ring(top - Z * 15, top + Z * 15, 15, 9, 2).union(ring(top - Z * 29, top + Z * 29, 8.8, 5.3))
    pin = bolt(top + Z * 68, -Z, 17, 7, 150, 5, 2).union(hexagon(top - Z * 68, -Z, 17, 9, 5.05))
    tube = lathe(top, d, [(length - 172, 7), (length - 172, r - 3), (length - 169, r), (length - 24, r), (length - 18, r - 5), (length - 14, 9), (length - 14, 0), (length - 40, 0), (length - 40, 7)])
    foot = ring(low - Z * 15, low + Z * 15, 17, 4.4, 2)
    lugs = cad(rod(low - Z * 30, low + Z * 30, 4.5), *(lug_with_nut(low + Z * s * 38.5) for s in (1, -1)))
    return {"shock-top": cad(cover, head), "fixed": cad(pin), "shock-low": cad(tube, foot), "lower-arm": lugs}


def lug_with_nut(q):
    """One flattened end of the shock absorber's cross bar, held up against the lower arm by a stud and a nut."""
    import cadquery as cq
    tab = cq.Workplane("XZ", origin=(q[0], q[1] + 3, q[2])).rect(18, 21).extrude(8).edges("|Y").fillet(6)
    return tab.union(rod(q - Y * 15, q + Y * 11, 4, 1)).union(hexagon(q - Y * 4, -Y, 13, 7))


def bump_stop():
    x, low, high = M.BUMP_STOP
    h, z = high - low, M.HUB[2] - 2
    rubber = lathe((x, high - .3, z), -Y, [(0, 0), (0, 19), (6, 20), (h * .35, 17), (h * .5, 17.5), (h * .85, 11), (h, 4), (h, 0)])
    return {"": cad(rod((x, high - 3, z), (x, high + 45, z), 4), hexagon((x, high + 36.4, z), Y, 13, 6.5, 4.05)), ":rubber": cad(rubber)}


# --- Stabiliser bar --------------------------------------------------------------------------------------------------------------------
def stabiliser_bar():
    eye = vec(*M.BAR_EYE)
    end = vec(*M.BAR_PATH[-1])
    half = smooth(np.vstack([np.array(M.BAR_PATH, float), eye - unit(eye - end) * 18.6]), 13)
    path = np.vstack([half[:0:-1] * (-1, 1, 1), half])
    path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > .5]]
    out = sweep(path, M.BAR, 12)
    up = LINK_AXIS
    loop = cad(ring(eye - up * 7.5, eye + up * 7.5, 21, 12, 2))
    return out + loop + mirrored(loop)


def stabiliser_mounting():
    """Rubber block round the bar, its clamp and the bracket on the chassis rail."""
    import cadquery as cq
    x = M.BAR_BUSH
    y, z = (float(v) for v in M.BAR_PATH[6][1:])
    work = lambda a, w: cq.Workplane("YZ", origin=(x + a, 0, 0))
    rubber = work(-22, 0).center(y + 3, z).rect(36, 34).extrude(44).edges("|X").fillet(9).cut(rod((x - 40, y, z), (x + 40, y, z), M.BAR + 1.4))
    collar = ring((x + 22.2, y, z), (x + 25.5, y, z), 24, M.BAR + 1.4, 1)
    strap = work(-16, 0).center(y + 3, z).rect(42.5, 40.5).extrude(32).edges("|X").fillet(12).cut(work(-17, 0).center(y + 3, z).rect(36.6, 34.6).extrude(34).edges("|X").fillet(9.3)).cut(
        cq.Workplane("XY").box(60, 20, 60).translate((x, y + 27, z)))
    tabs = cq.Workplane("XY").box(32, 3.2, 26).translate((x, y + 15.4, z + 32)).cut(rod((x, y, z + 34), (x, y + 40, z + 34), 4.3))
    bracket = cq.Workplane("XY").box(66, 4, 104).translate((x, y + 23.3, z)).edges("|Y").fillet(10)
    wall = cq.Workplane("XY").box(4, 52, 104).translate((x + 31, y + 47, z)).edges("|X").fillet(8)
    screw = bolt((x, y + 13.7, z + 34), Y, 13, 6, 22, 4, 2)
    return {"": cad(collar, strap, tabs, bracket.union(wall), screw), ":rubber": cad(rubber)}


def stabiliser_link():
    a, b, up = LINK_LOW, LINK_TOP, LINK_AXIS
    s = lambda p: float(np.dot(p - a, up))
    low, high = s(EYE), s(vec(*M.BAR_EYE))
    solids = [hexagon(a + up * 5, -up, 13, 6), rod(a + up * 4.9, a + up * 190, 4, 1), hexagon(b - up * 3, up, 13, 7, 4.05)]
    washer = lambda t: ring(a + up * (t - .8), a + up * (t + .8), 17, 4.1)

    def rubber(c, below, above, half):
        e, f = min(half + 6, below - .6), min(half + 6, above - .6)
        return lathe(a + up * c, up, [(-below, 4.2), (-below, 14.5), (-e, 17.5), (-half - .3, 17.5), (-half - .3, 11.3), (half + .3, 11.3), (half + .3, 17.5), (f, 17.5), (above, 14.5), (above, 4.2)])
    first, last = 5 + 1.8, s(b) - 3 - 1.8
    top_reach, low_top = last - high, low + ROD_EYE + 10                                 # [1] rubber above the strut rod's eye
    solids += [washer(first - .9), washer(low_top + .9), washer(last + .9), washer(high - top_reach - .9)]
    solids += [ring(a + up * (low_top + 1.9), a + up * (high - top_reach - 1.9), 7, 4.3, .8)]
    return {"": cad(*solids), ":rubber": cad(rubber(low, low - first, low_top - low, ROD_EYE), rubber(high, top_reach, top_reach, 7.5))}


# --- Steering knuckle ------------------------------------------------------------------------------------------------------------------------
STEER_EYE = vec(*M.ROD_END) + KINGPIN * 32                                        # the rod end's taper sits in this eye
CALIPER_X = 641.                                                                  # [m] inner face of the knuckle's ears for the caliper
CALIPER_AT = [vec(CALIPER_X, M.HUB[1] + s * M.CALIPER_BOLTS / 2, M.HUB[2] - 60) for s in (1, -1)]


def knuckle():
    """Forging in the shape of a C: the two eyes reach inwards from a spine beside the wheel, the stub axle points outwards."""
    y, z = M.HUB[1:]
    face = M.UPRIGHT_FACE
    boss = drum((face - 28, y, z), (face, y, z), 40, 5)
    pads = [drum((face - 16, y + 45 * np.sin(t), z + 45 * np.cos(t)), (face, y + 45 * np.sin(t), z + 45 * np.cos(t)), 11, 2) for t in SHIELD_BOLTS]
    upper = oval([UPPER_EYE + vec(3, 0, 0), vec(634, 358, z - 1), vec(646, 340, z), vec(645, 312, z), vec(641, 290, z)], [17, 18, 21, 28, 32], [11, 11, 11, 13, 13], Z, 10)
    lower = oval([LOWER_EYE + vec(3, 0, 0), vec(638, 211, z + 7), vec(648, 224, z + 5), vec(645, 248, z + 2), vec(641, 268, z)], [17, 18, 21, 28, 32], [10.5, 10.5, 11, 13, 13], Z, 10)
    eyes = [drum(UPPER_EYE - KINGPIN * 12, UPPER_EYE + KINGPIN * 12, 18.5, 2.5), drum(LOWER_EYE - KINGPIN * 11, LOWER_EYE + KINGPIN * 11, 18.5, 2.5)]
    e = STEER_EYE
    arm = oval([(645, y - 28, z + 20), (644, y - 22, z + 58), e - vec(1, 1, 12)], [16, 13, 12.5], [11, 10, 9.5], Y, 10)
    steer = drum(e - KINGPIN * 9, e + KINGPIN * 9, 15, 2)
    lugs = [drum(q, q + X * 14, 15, 2) for q in CALIPER_AT]
    ribs = [limb([vec(face - 13, y + s * 24, z - 16), q + X * 7], [13, 11]) for s, q in zip((1, -1), CALIPER_AT)]
    body = common(join(boss, upper, lower, *pads, *eyes, arm, steer, *lugs, *ribs, k=9), lambda p: p[:, 0] - face)
    tools = [turned(UPPER_EYE, KINGPIN, [(-30, 7.1), (0, 7.75), (30, 8.5), (30, 0), (-30, 0)]), turned(LOWER_EYE, KINGPIN, [(-30, 8.6), (0, 7.75), (30, 6.9), (30, 0), (-30, 0)]),
             turned(e, KINGPIN, [(-30, 7.0), (0, 6.4), (30, 5.8), (30, 0), (-30, 0)]),
             drum(UPPER_EYE - KINGPIN * 12, UPPER_EYE - KINGPIN * 40, 14), drum(LOWER_EYE + KINGPIN * 11, LOWER_EYE + KINGPIN * 40, 14), drum(e + KINGPIN * 9, e + KINGPIN * 26, 12)]                       # room to turn the nuts
    tools += [drum(UPPER - KINGPIN * 5, UPPER - KINGPIN * 17.7, 22), drum(LOWER + KINGPIN * 5, LOWER + KINGPIN * 28.8, 22), drum(vec(*M.ROD_END) - KINGPIN * 25, vec(*M.ROD_END) + KINGPIN * 22.9, 26)]    # and for the joints
    tools += [drum(q - X * 20, q + X * 40, 6.2) for q in CALIPER_AT] + [block(vec(CALIPER_X - 20, M.HUB[1], M.HUB[2] - 65), (20, 60, 19.5))]                  # flat faces for the hose's bracket
    tools += [drum((face - 15, y + 45 * np.sin(t), z + 45 * np.cos(t)), (face + 4, y + 45 * np.sin(t), z + 45 * np.cos(t)), 4.1) for t in SHIELD_BOLTS]
    mesh = surface(cut(body, *tools), (572, 185, 1180), (662, 392, 1432), 1.6, 3800)
    ri, ro, t = M.BEARING_IN[0], M.BEARING_OUT[0], M.SPINDLE_THREAD
    inner, outer = BEARING_AT
    land = M.SEAL[0] - .1
    stub = lathe((face - .5, y, z), X, [(-14, 0), (-14, 21), (0, 26), (8, 25), (16, land + 1), (18, land), (inner - face - 1.2, land), (inner - face - .8, ri + 4), (inner - face, ri + 4), (inner - face, ri - .1),
                                      (inner - face + 17, ri - .1), (inner - face + 20, ri - 1), (outer - face - 14, ro + .4), (outer - face - 13, ro - .1), (outer - face - .4, ro - .1), (outer - face, t),
                                      (M.HUB_FACE + 8 - face, t), (M.HUB_FACE + 9.5 - face, t - 1.5), (M.HUB_FACE + 9.5 - face, 0)]).cut(rod((BEARING_AT[1] + 16, y - 20, z), (BEARING_AT[1] + 16, y + 20, z), 1.8))
    return mesh + cad(stub)


SHIELD_BOLTS = [np.radians(a) for a in (25, 150, 268)]                              # three M8 screws, angles from straight ahead
BEARING_AT = (688., 742.)                                                           # x of the back of the inner bearing and of the outer end of the outer one
