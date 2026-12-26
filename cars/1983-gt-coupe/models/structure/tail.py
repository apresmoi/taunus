"""Behind the seats and in the boot: board behind the backrest, parcel shelf, inner side panels, rear beam, bumper arms, spare wheel and
jack; and the rubber round the fixed windows and the drains in the doors, which are placed on the shapes of the bodywork."""
import json
import struct

import numpy as np

import floor as F
import measurements as M
from part import Part, pair
from sheet import UPRIGHT, box, cut, field, frame, in_rect, join, lighter, line, loft, mirrored, placed, rect, rod, rounded, skin, slab, slot, solid, spread, step, turned, unit

STEEL, RUBBER, BOARD, ALLOY = "painted steel", "rubber", "fibreboard", "aluminium"
UP = (0, 1, 0)
SIDEWAYS = np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)          # outline in z and y, thick towards the passenger's side
BODY = M.Path(__file__).resolve().parent.parent / "body/taunus-coupe.glb"


# --- cabin ------------------------------------------------------------------------------------------------------------------
def wider(outline, by):
    """The outline of a convex hole with every edge moved outwards."""
    p = np.asarray(outline, float)
    way = unit(np.roll(p, -1, 0) - p)
    turn = np.sign(sum(np.cross(np.append(a, 0), np.append(b, 0))[2] for a, b in zip(way, np.roll(way, -1, 0))))
    out = np.stack([way[:, 1], -way[:, 0]], 1) * turn
    corner = (out + np.roll(out, 1, 0)) / (1 + (out * np.roll(out, 1, 0)).sum(1, keepdims=True))
    return p + corner * by


def pierced(outline, thick, at, axes, holes, r=9.0, rim=3.0, wide=8.0):
    """A flat panel with openings whose edges are pressed up into a rim."""
    shapes = [rounded(h, r, 3, True) for h in holes]
    rims = [slab(rounded(wider(h, wide), r + wide * .6, 3, True), thick + rim, at, axes) for h in holes]
    return cut(join(slab(outline, thick, at, axes), *rims), *[slab(h, 60, np.asarray(at, float) - np.asarray(axes)[:, 2] * 30, axes) for h in shapes])


lean = lambda y: M.BACKREST["foot"][0] + (M.BACKREST["top"][0] - M.BACKREST["foot"][0]) * (y - M.BACKREST["foot"][1]) / (M.BACKREST["top"][1] - M.BACKREST["foot"][1])      # z of the board's front face


def shelf_y(X, Z):
    """Upper side of the parcel shelf: it steps up behind its middle."""
    a, b = M.SHELF["riser"]
    return M.SHELF["y"] + M.SHELF["high"] * step(a - Z, a - b)


def shelf():
    """Parcel shelf with its sunken fields, the ribs over its step, the edge down behind the backrest and the one up to the window."""
    s = M.SHELF
    (z0, z1), half, (zr, yr) = s["z"], s["half"], s["rear"]
    xs, zs, long, wide = M.SPEAKER

    def height(X, Z):
        side = np.abs(X)
        y = shelf_y(X, Z)
        for a, b, c, d in ((135, 262, -1412, -1300), (300, 408, -1412, -1300), (126, 420, -1660, -1556), (0, 46, -1660, -1556)):
            y = y - 6 * step(in_rect(side, Z, a, b, c, d, 10), 6)
        for a, b in ((52, 114), (424, 492)):
            y = y + 4 * step(in_rect(side, Z, a, b, -1700, -1440, 8), 6)
        return y
    x = spread((-half, half, 9))
    z = spread((z1, s["riser"][1], 8), (s["riser"][1], s["riser"][0], 4), (s["riser"][0], z0, 8))
    top = field(x, z, height, M.SHEET)
    drop = [(0, 0), (.04, 0), (.24, 0), (.32, 3.5), (.52, 3.5), (.60, 0), (1, 0)]                      # a long bead runs along the front edge
    front = skin(np.array([[(a, s["y"] + .5 - s["flange"] * k, lean(s["y"] - s["flange"] * k) - 9 + (w if abs(a) < half - 40 and abs(a) > 36 else 0)) for k, w in drop] for a in spread((-half, half, 26))]), M.SHEET)
    rear = skin(np.array([[(a, s["y"] + s["high"] + .4 + (yr - s["y"] - s["high"]) * k, z1 + .4 + (zr - z1) * k ** .7) for k in (0, .15, .4, .7, 1)] for a in spread((-half, half, 60))])[:, ::-1], M.SHEET)
    speakers = [slab(slot((g * xs - long / 2 + wide / 2, -zs), (g * xs + long / 2 - wide / 2, -zs), wide / 2, 12), 80, (0, s["y"] - 20, 0), UPRIGHT) for g in (1, -1)]
    return cut(join(top, lighter(front), rear), *speakers)


def shelf_end():
    """The end of the shelf, driver's side: its top runs on to the side panel, and a plate with a large opening stands on the wheel arch."""
    s, (foot_x, foot_y) = M.SHELF, M.SHELF_END["foot"]
    x0, x1, y = s["half"] + 1, s["end"], s["y"]
    z = spread((s["z"][1], s["riser"][1], 40), (s["riser"][1], s["riser"][0], 5), (s["riser"][0], s["z"][0], 40))
    edge = lambda Z: x1 - 40 * np.clip((s["riser"][1] + 10 - Z) / (s["riser"][1] - s["z"][1]), 0, 1)                    # behind the step the car narrows towards the window
    top = cut(field(np.linspace(0, 1, 7), z, shelf_y, M.SHEET, lambda U, Z: (x0 + (edge(Z) - x0) * U, Z)), rod((640, y - 20, -1420), (640, y + 20, -1420), 17, 28))
    y0, y1 = foot_y, y + .6                                                                             # the plate leans like the board
    way = unit((0, y1 - y0, lean(y1) - lean(y0)))
    axes = np.stack([(1.0, 0, 0), way, np.cross((1.0, 0, 0), way)], 1)
    up = lambda b: (b - y0) / way[1]
    plate = pierced([(foot_x, 0), (x1, 0), (x1, up(y1)), (x0, up(y1)), (x0, up(y1 - 34))], M.SHEET, (0, y0, lean(y0) - 6), axes, [[(a, up(b)) for a, b in M.SHELF_END["opening"]]])
    return join(top, plate, box((foot_x, x1), (foot_y, foot_y + M.SHEET), (lean(foot_y) - 26, lean(foot_y) - 5)))


back_half = line(M.BACKREST["half"])


def backrest():
    """The board behind the backrest, with lower corners, the notch over the tunnel and the holes that hold it."""
    b = M.BACKREST
    (za, ya), (zb, yb) = b["top"], b["foot"]
    y = np.unique(np.concatenate([np.linspace(yb, ya, 10), [a for a, _ in b["half"]]]))
    panel = skin(np.array([[(x, c, lean(c)) for x in np.linspace(-float(back_half(c)), float(back_half(c)), 9)] for c in y]), 3)
    way = unit((0, za - zb, -(ya - yb)))
    at = lambda x, c: np.array([x, c, lean(c)])
    holes = [rod(at(x, c) - way * 20, at(x, c) + way * 20, r, 20) for x, c, r in ((468, 832, 7), (-468, 832, 7), (395, 566, 7), (-395, 566, 7))]
    holes += [slab(slot((x - 9, 0), (x + 9, 0), 3), 40, at(0, c) - way * 20, np.stack([(1.0, 0, 0), np.cross(way, (1.0, 0, 0)), way], 1)) for x, c in ((-150, 890), (80, 890), (-40, 566))]
    x0, less = b["corner"]
    x1, x2, high = b["notch"]
    return cut(panel, *[box(tuple(sorted((g * x0, g * 600))), (ya - less, ya + 20), (za - 40, za + 60)) for g in (1, -1)], *holes, box((x1, x2), (yb - 10, yb + high), (zb - 40, zb + 40), 4))


def shelf_brace():
    """Bar before the board, from the shelf outwards to the floor."""
    (xa, ya), (xb, yb) = M.BRACE
    p, q = np.array([xa, ya, lean(ya) + 2.2]), np.array([xb, yb, lean(yb) + 2.2])
    out = unit((0, M.BACKREST["foot"][0] - M.BACKREST["top"][0], M.BACKREST["top"][1] - M.BACKREST["foot"][1]))            # forwards from the board
    way = unit(q - p)
    axes = np.stack([np.cross(out, way), out, way], 1)
    long = float(np.linalg.norm(q - p))
    flat = rounded([(-20, 0), (-13, 0), (-10, 13), (-3, 13), (0, 3), (3, 13), (10, 13), (13, 0), (20, 0)], [0, 1.5, 2, 2, 1.5, 2, 2, 1.5, 0], 2)[::-1]      # two ridges, as in the drawing
    return placed(skin(np.array([np.column_stack([flat, np.full(len(flat), t)]) for t in (0, long)]), 1.6), p, axes)


arch_roof = lambda z: M.WHEELHOUSE[1] + np.sqrt(np.maximum(M.WHEELHOUSE[2] ** 2 - (np.asarray(z, float) - M.WHEELHOUSE[0]) ** 2, 0))


def quarter_panel():
    """Inner panel under the rear side window, down to the wheel arch, with its openings."""
    (cz, cy, r), t = M.WHEELHOUSE, np.linspace(.37, 1.13, 12)                                      # 14 outside the arch, by angle
    outline = M.QUARTER + [(cz + (r + 14) * np.cos(a), cy + (r + 14) * np.sin(a)) for a in t] + M.QUARTER_BACK
    panel = pierced(outline, M.SHEET, (M.QUARTER_X + M.SHEET, 0, 0), SIDEWAYS, M.QUARTER_HOLES)
    top = box((M.QUARTER_X, M.QUARTER_X + 22), (M.QUARTER[0][1] - M.SHEET, M.QUARTER[0][1]), (M.QUARTER[0][0], M.QUARTER[1][0]))
    return cut(join(panel, top), *[rod((M.QUARTER_X - 9, y, a), (M.QUARTER_X + 9, y, a), 12, 20) for a, y in M.QUARTER_ROUND])


def quarter_rail():
    """Channel from the door post to the wheel arch, behind the web between the panel's openings."""
    (za, ya), (zb, yb), wide, deep = M.QUARTER_RAIL
    p, q = np.array([M.QUARTER_X + M.SHEET + .2, ya, za]), np.array([M.QUARTER_X + M.SHEET + .2, yb, zb])
    axes = frame(q - p, (1, 0, 0))
    long, w = float(np.linalg.norm(q - p)), wide / 2
    flat = rounded([(-w, 0), (-w + 13, 0), (-w + 17, deep), (w - 17, deep), (w - 13, 0), (w, 0)], [0, 2, 5, 5, 2, 0], 3)[::-1]
    side = axes[:, 1] * np.sign(axes[0, 1])
    bar = placed(skin(np.array([np.column_stack([flat, np.full(len(flat), t)]) for t in (0, long)])[:, ::-1], 1.4), p, np.stack([np.cross(side, axes[:, 2]), side, axes[:, 2]], 1))
    return cut(bar, *[rod(p + axes[:, 2] * t + side * 10, p + axes[:, 2] * t + side * 40, 11, 20) for t in (90, 250, 410)])


def pillar_strut():
    """Flat strut from the foot of the door post to the wheel arch, with two beads."""
    z0, (y0, y1), x = M.PILLAR_STRUT["z"], M.PILLAR_STRUT["y"], M.PILLAR_STRUT["x"]
    end = lambda y: M.WHEELHOUSE[0] + np.sqrt(M.WHEELHOUSE[2] ** 2 - (y - M.WHEELHOUSE[1]) ** 2) + 14
    y = np.linspace(y0, y1, 21)
    push = 6 * (step(9 - np.abs(y - y0 - 26), 5) + step(9 - np.abs(y - y1 + 26), 5))
    return lighter(skin(np.array([[(x + w, b, z0 + (float(end(b)) - z0) * s) for b, w in zip(y, push)] for s in (0, 1)]), 1.4))


def hinge_panel():
    """Upright panel between the shelf's end and the wheel arch, which carries the hinge of the boot lid."""
    h = M.HINGE_PANEL
    z0, z1, high = h["top"]
    a, b = h["foot"]
    foot = [(z, float(arch_roof(z)) + 7) for z in np.linspace(b, a, 7)]
    outline = [(z0, high), (z1, high), *foot]
    t = np.linspace(.15, 2.0, 9)
    arc = lambda r: [(-1590 + r * np.cos(k), 880 + r * np.sin(k)) for k in t]
    slotted = np.vstack([arc(58), arc(47)[::-1]])
    panel = cut(pierced(outline, 1.2, (h["x"], 0, 0), SIDEWAYS, M.HINGE_PANEL_HOLES), slab(slotted, 20, (h["x"] + 10, 0, 0), SIDEWAYS))
    edge = lambda p, q: skin(np.array([[(h["x"] + w, *(np.array(c)[::-1])) for w in (-.2, 12)] for c in (p, q)]), 1.2)
    return join(panel, edge((z1, high), foot[0]), edge(foot[-1], (z0, high)))


# --- boot ----------------------------------------------------------------------------------------------------------------------
def rear_beam():
    """Upright panel across the end of the boot floor, with the long pressed box in its middle. Over the rails it stands on the raised sides, and its
    ends reach higher."""
    (y0, y1), z, half, (x1, y2) = M.REAR_BEAM["y"], M.REAR_BEAM["z"], M.REAR_BEAM["half"], M.REAR_BEAM["ends"]

    def push(x, y):
        out = 12 * step(in_rect(x, y, -270, 245, y0 + 16, y0 + 66, 16), 13)                  # [w] C3F14
        for a in (-500, -430, -360, 330, 500):                                         # [d] c21 fig 11: upright ribs
            out = out + 7 * step(in_rect(x, y, a - 13, a + 13, y0 + 14, y1 - 20, 10), 8)
        return out
    bend = lambda a: 6 * (a / 640) ** 2
    X, Y = np.meshgrid(spread((-half, half, 7)), spread((y0, y1, 6), (y1, y2, 19)), indexing="ij")
    sheet = lighter(skin(np.stack([X, Y, z + bend(X) + push(X, Y)], -1), M.SHEET), .25)
    top = skin(np.array([[(a, y1 - .4, z + bend(a) + w) for w in (0, 9, 18)] for a in spread((-x1 + 4, x1 - 4, 60))])[:, ::-1], M.SHEET)
    holes = [slab(slot((a, y1 - 62), (a, y1 - 42), 9), 60, (0, 0, z - 20), np.eye(3)) for a in (-300, 300)] + [rod((g * 716, 612, z - 20), (g * 716, 612, z + 40), 11, 24) for g in (1, -1)]
    x, y, r = M.PLATE_LAMP_HOLE
    holes.append(rod((x, y, z - 20), (x, y, z + 40), r, 20))
    foot = float(F.wall_x(z)) - .5 * (M.PLATFORM_Y - M.BOOT_FLOOR_Y)
    steps = [slab([(g * foot, y0 - 9), (g * (foot + 30), M.PLATFORM_Y + 1.6), (g * 900, M.PLATFORM_Y + 1.6), (g * 900, y0 - 9)], 80, (0, 0, z - 30), np.eye(3)) for g in (1, -1)]
    above = slab([(-x1, y1 + .6), (x1, y1 + .6), (x1, y2 + 9), (-x1, y2 + 9)], 80, (0, 0, z - 30), np.eye(3))
    return cut(join(cut(sheet, above), top), *holes, *steps)


def rear_arm():
    """Arm of the rear bumper: a channel in the end of the rear rail, held by two bolts from the boot, with a plate at its end."""
    a = M.REAR_ARM
    (x0, x1), (y0, y1), (z0, z1), (p0, p1, q0, q1) = a["x"], a["y"], a["z"], a["plate"]
    q = rounded([(x1, y1), (x0, y1), (x0, y0), (x1, y0)], [0, 5, 5, 0], 3)
    arm = skin(np.array([np.column_stack([q, np.full(len(q), z)]) for z in (z0 + 2, z1)]), 3)
    plate = slab(rect(p0, p1, q0, q1, 6), 3, (0, 0, z0), np.eye(3))
    web = slab([(x0 + 3, z0 + 90), (x0 + 3, z0 + 3), (p0 + 14, z0 + 3)], 3, (0, y1, 0), np.stack([(1.0, 0, 0), (0, 0, 1.0), (0, -1.0, 0)], 1))
    holes = [slab(slot((x, q1 - 34), (x, q1 - 20), 5.5), 12, (0, 0, z0 - 4), np.eye(3)) for x in (p0 + 18, p1 - 18)]
    middle = (x0 + x1) / 2 + 3
    holes += [slab(slot((middle, -z - 12), (middle, -z + 12), 5.5), 60, (0, y0 - 10, 0), UPRIGHT) for z in M.REAR_ARM_BOLTS]
    bolts = [join(turned([(0, 0), (11, 0), (11, 2), (8.5, 2), (8.5, 8), (0, 8)], (middle, M.PLATFORM_Y + M.SHEET + .3, z), UP, 6), rod((middle, y0 - 8, z), (middle, M.PLATFORM_Y + 2, z), 5, 12)) for z in M.REAR_ARM_BOLTS]
    return join(cut(join(arm, plate, web), *holes), *bolts)


def spare_wheel():
    """A 13 inch alloy wheel like the four on the road, lying in its well with the outer side up, and its tyre."""
    r, w = M.SPARE_TYRE
    side = [(168, 27), (168, 16.5), (184, 14.5), (200, 5), (216, .8), (236, 0), (258, 2.5), (276, 11), (286, 24), (r, 40), (r, w / 2 - 6), (r - 4, w / 2 - 5), (r - 4, w / 2)]     # from the bead over the side wall to the tread
    hollow = [(281, w / 2), (281, 34), (270, 20), (252, 11), (232, 9), (208, 13), (190, 23)]
    other = lambda half: [(a, w - b) for a, b in half[-2::-1]]
    tyre = turned(side + other(side) + [(a, w - b) for a, b in hollow[::-1]] + hollow[1:], (0, 0, 0), UP, 56)
    rim = [(178, 6), (182, 10), (176, 14), (165, 14), (163, 40), (146, 52), (143, 100), (163, 126), (165, w - 14), (176, w - 14), (182, w - 10), (178, w - 6), (172, w - 11), (161, w - 11), (159, 128), (139, 102), (142, 50), (159, 38), (161, 11), (172, 11)]
    count, r0, r1, spoke = M.SPARE_SLOTS
    disc = turned([(29, w - 66), (62, w - 66), (70, w - 46), (112, w - 38), (163, w - 28), (163, w - 14), (112, w - 22), (72, w - 28), (58, w - 50), (29, w - 50)], (0, 0, 0), UP, 48)
    a = np.arange(count) * 2 * np.pi / count
    corners = [(k, half_) for k, half_ in ((r0, np.pi / count - spoke / 2 / r0), (r1, np.pi / count - spoke / 2 / r1))]
    slots = [slab(rounded([(k * np.cos(t + g * h), k * np.sin(t + g * h)) for (k, h), g in ((corners[0], -1), (corners[1], -1), (corners[1], 1), (corners[0], 1))], 4, 2, True), 80, (0, w - 70, 0), UPRIGHT) for t in a]
    holes = [rod((54 * np.cos(t), w - 80, 54 * np.sin(t)), (54 * np.cos(t), w, 54 * np.sin(t)), 8, 14) for t in np.arange(4) * np.pi / 2 + .4]
    wheel = join(turned(rim, (0, 0, 0), UP, 56), cut(disc, *slots, *holes))
    x, z = M.SPARE["at"]
    tilt = np.radians(M.SPARE["tilt"])
    axes = np.array([[1, 0, 0], [0, np.cos(tilt), -np.sin(tilt)], [0, np.sin(tilt), np.cos(tilt)]]).T
    at = np.array([x, M.SPARE["low"], z])
    return placed(tyre, at, axes), placed(wheel, at, axes)


def wheel_bracket():
    """The bracket on the well's ridge, the plate over the wheel's hub and the long bolt between them."""
    x, z = M.SPARE["at"]
    y = float(F.well_y(np.array(x), np.array(z))) + M.WELL_RIB[3] + 1.4
    q = rounded([(-46, 0), (-26, 0), (-20, 38), (20, 38), (26, 0), (46, 0)], [0, 4, 8, 8, 4, 0], 3)
    strap = placed(skin(np.array([np.column_stack([q, np.full(len(q), s)]) for s in (-15, 15)]), 2.5), (x, y - 8, z), np.eye(3))
    high = M.SPARE["low"] + M.SPARE_TYRE[1] - 21                                                      # on the ring round the hub
    flat = rounded([(-80, 0), (-44, 0), (-30, 11), (30, 11), (44, 0), (80, 0)], [0, 8, 8, 8, 8, 0], 3)
    plate = placed(skin(np.array([np.column_stack([flat, np.full(len(flat), s)]) for s in (-34, 34)]), 3), (x, high, z), np.eye(3))
    head = turned([(0, 0), (12, 0), (12, 2), (7.5, 2), (7.5, 8), (0, 8)], (x, high + 14.2, z), UP, 6)
    return join(strap, plate, head, rod((x, y + 14, z), (x, high + 15, z), 4, 12), turned([(4, 0), (9, 0), (9, 8), (4, 8)], (x, y + 18, z), UP, 6))


def jack():
    """Ford's pillar jack, standing on its foot before the fuel filler and leaning forwards; its bracket, clamp and wing nut."""
    (x, z), lean_ = M.JACK["at"], np.radians(M.JACK["lean"])
    (w, d), (bw, bd, bh), long = M.JACK["column"], M.JACK["base"], M.JACK["long"]
    up = np.array([0, np.cos(lean_), np.sin(lean_)])
    floor = M.PLATFORM_Y + M.SHEET + .4
    origin = np.array([x, floor + (bd / 2 + 4) * np.sin(lean_) + 4, z])
    axes = np.stack([(1.0, 0, 0), up, np.cross((1.0, 0, 0), up)], 1)                                   # across, along the column, forwards
    ring = lambda a, b, h: [(p, h, -q) for p, q in rounded([(-a, -b), (a, -b), (a, b), (-a, b)], 6, 2, True)]
    column = loft([ring(w / 2, d / 2, h) for h in (bh - 1, long)])
    inner = loft([ring(w / 2 - 5, d / 2 - 5, h) for h in (long - 2, long + 26)])
    foot = skin(np.array([[(a, c, b) for b, c in rounded([(-bd / 2 + 7, 2), (-bd / 2, 0), (-bd / 2, bh), (bd / 2, bh), (bd / 2, 0), (bd / 2 - 7, 2)], [0, 3, 7, 7, 3, 0], 3)] for a in (-bw / 2, bw / 2)])[:, ::-1], 2.5)
    arm = skin(np.array([[(a, h, b) for a, b in rounded([(-15, d / 2 + 1), (-15, d / 2 + 24), (15, d / 2 + 24), (15, d / 2 + 1)], [0, 5, 5, 0], 3)] for h in (52, long - 70)]), 2.5)      # the lifting arm, folded down
    pin = rod((-w / 2 - 9, long - 84, d / 2 + 11), (w / 2 + 9, long - 84, d / 2 + 11), 6, 14)
    lugs = [slab([(d / 2 - 14, long - 104), (d / 2 + 22, long - 100), (d / 2 + 22, long - 70), (d / 2 - 14, long - 48)], 3, (g * (w / 2 + 1.5) + 1.5, 0, 0), SIDEWAYS) for g in (1, -1)]
    body = placed(join(column, inner, foot, arm, pin, *lugs), origin, axes)
    # what holds it: bracket with two prongs in rubber, long bolt, clamp and wing nut
    base = box((x - 58, x + 58), (floor - .3, floor + 1.7), (z - 54, z + 14), 6)
    prongs = [box((x + g * 46 - 13, x + g * 46 + 13), (floor, floor + 17), (z - 4, z - 1.5)) for g in (1, -1)]
    along = lambda a, h, b: origin + axes @ np.array([a, h, b])
    rear = -d / 2 - 14
    start = along(0, 0, rear) + np.array([0, floor - along(0, 0, rear)[1], 0])
    screw = rod(start, along(0, 158, rear), 4.5, 12)
    clamp = placed(slab(rect(-15, 15, -d / 2 - 28, d / 2 + 30, 4), 3, (0, 146, 0), np.stack([(1.0, 0, 0), (0, 0, 1.0), (0, -1.0, 0)], 1), [rect(-w / 2 - 1, w / 2 + 1, -d / 2 - 1, d / 2 + 1)]), origin, axes)
    nut = placed(join(turned([(3, 146.5), (10, 146.5), (8, 160), (3, 160)], (0, 0, rear), UP, 14), *[slab([(g * 4, 151), (g * 16, 156), (g * 30, 170), (g * 26, 174), (g * 13, 162), (g * 4, 159)], 4, (0, 0, rear), np.eye(3), middle=True) for g in (1, -1)]), origin, axes)
    rubbers = [cut(box((x + g * 46 - 16, x + g * 46 + 16), (floor + 6, floor + 19), (z - 8, z + 2.5), 3), box((x + g * 46 - 13.3, x + g * 46 + 13.3), (floor, floor + 17.2), (z - 4.2, z - 1.3))) for g in (1, -1)]
    return join(body, base, *prongs, screw, clamp, nut, *rubbers)


def wheel_wrench():
    """The wheel wrench in its two clips on the raised side."""
    (xa, za), (xb, zb), r = M.WRENCH
    floor = M.PLATFORM_Y + M.SHEET + .3
    a, b = np.array([xa, floor + 17, za]), np.array([xb, floor + 17, zb])
    way = unit(b - a)
    bend = unit(np.array([.86, 0, .5]))
    c = a + bend * 44
    parts = [rod(a, b, r, 14), rod(a, c, r, 14), turned([(0, 0), (r, 0), (r, 6), (0, 6)], a - (0, 3, 0), UP, 14), cut(rod(c - bend * 4, c + bend * 24, 14.5, 20), rod(c + bend * 6, c + bend * 30, 9.6, 6))]
    q = rounded([(-11, 31), (-8, 25), (-9, 15), (-9, 0), (9, 0), (9, 15), (8, 25), (11, 31)], [0, 2, 4, 3, 3, 4, 2, 0], 2)
    side = np.cross(UP, way)
    clips = []
    for t in (.17, .80):
        p = a + (b - a) * t - (0, 17, 0)
        clips.append(placed(skin(np.array([np.column_stack([q, np.full(len(q), s)]) for s in (-9, 9)]), 1.2), p, np.stack([side, np.array(UP, float), way], 1)))
        clips.append(turned([(0, 1), (6, 1), (4.5, 4), (0, 4)], p, UP, 12))
    return join(*parts, *clips)


# --- on the shapes of the bodywork -------------------------------------------------------------------------------------------------
class BodyFile:
    """Just enough of a .glb reader to fetch the glass of the bodywork."""

    def __init__(self, path):
        raw = path.read_bytes()
        size = struct.unpack("<I", raw[12:16])[0]
        self.doc, self.data = json.loads(raw[20:20 + size]), raw[28 + size:]

    def _read(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        kind, wide = {5123: "u2", 5125: "u4", 5126: "f4"}[a["componentType"]], {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(self.data, kind, a["count"] * wide, view.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], wide)

    def glass(self, node):
        """Points (mm) and triangles of the node's glass."""
        mesh = self.doc["meshes"][next(n for n in self.doc["nodes"] if n["name"] == node)["mesh"]]
        part = next(p for p in mesh["primitives"] if self.doc["materials"][p["material"]]["name"].startswith("glass"))
        return self._read(part["attributes"]["POSITION"]).astype(float) * 1000, self._read(part["indices"]).reshape(-1, 3).astype(int)


def outline(points, faces):
    """The outer edge of a surface: points in order and the surface's normals there."""
    key = np.round(points * 20).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    v, f = points[first], back.ravel()[faces]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    normal = np.zeros_like(v)
    for k in range(3):
        np.add.at(normal, f[:, k], n)
    edge = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    seen = {tuple(e) for e in edge}
    after = {a: b for a, b in edge.tolist() if (b, a) not in seen}
    best = []
    while after:
        loop = [next(iter(after))]
        while loop[-1] in after:
            loop.append(after.pop(loop[-1]))
        best = max(best, loop, key=len)
    loop = best[:-1] if best[0] == best[-1] else best
    return v[loop], unit(normal[loop])


def window_seal(node):
    """The rubber around a fixed window. Its outer lip is part of the window in models/body; this is what sits behind: one groove
    holds the glass, the other the edge of the body."""
    p, n = outline(*BodyFile(BODY).glass(node))
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1))])
    count = max(60, int(t[-1] / 26))
    s = np.linspace(0, t[-1], count, endpoint=False)
    q = np.stack([np.interp(s, t, np.append(p[:, k], p[0, k])) for k in range(3)], 1)
    m = unit(np.stack([np.interp(s, t, np.append(n[:, k], n[0, k])) for k in range(3)], 1))
    way = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0))
    side = unit(np.cross(m, way))
    side *= np.sign(((q.mean(0) - q) * side).sum(1, keepdims=True).mean())                    # towards the middle of the window
    lip, deep, glass = M.SEAL_LIP, M.SEAL_DEEP, M.SEAL_GLASS
    #   (towards the glass, outwards from its surface)
    flat = np.array([(lip, -glass - .3), (lip + 1, -glass - 3), (lip - 2, -glass - 5.5), (1, -deep + 3), (-3, -deep), (-9, -deep), (-13, -deep + 3), (-14, -deep + 7), (-5.5, -deep + 7.5), (-5.5, -deep + 9),
                     (-13, -deep + 9), (-12, -1.4), (-2, -1.4), (-2, -glass - .3)])
    rings = np.array([a + s_ * u + h * w for a, u, w in zip(q, side, m) for s_, h in flat]).reshape(count, len(flat), 3)
    index = np.arange(count * len(flat)).reshape(count, len(flat))
    a, b = index.ravel(), np.roll(index, -1, 0).ravel()
    c, d = np.roll(np.roll(index, -1, 0), -1, 1).ravel(), np.roll(index, -1, 1).ravel()
    return lighter(solid(rings.reshape(-1, 3), np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])), .15)


def door_drains():
    """The rubber flaps over the three slots in the door's lower edge."""
    out = []
    tilt = np.arctan2(337 - 318, 770 - 716)
    axes = np.stack([(np.cos(tilt), -np.sin(tilt), 0), (np.sin(tilt), np.cos(tilt), 0), (0, 0, 1.0)], 1)
    for a, b in M.DOOR_DRAIN_Z:
        mid, half = (a + b) / 2, abs(a - b) / 2
        base = np.array([743.0, 327.2 - (1.4 if mid < -300 else 0), mid])
        flap = placed(box((-15, 13), (-3.0, -1.4), (-half, half), 4), base, axes)
        knobs = [placed(rod((-7, -2, s * (half - 9)), (-7, -.6, s * (half - 9)), 4, 12), base, axes) for s in (1, -1)]
        lip = placed(box((-15, -11.5), (-6, -1.6), (-half + 3, half - 3)), base, axes)
        out.append(join(flap, lip, *knobs))
    return join(*out)


def parts():
    seen = "Hidden behind the trim; from the catalogue's drawing"
    yield Part("parcel-shelf", "Parcel shelf", "Panel portapaquetes", shelf(), STEEL, "drawing", "Form from the catalogue's drawing, height under the measured trim; two loudspeakers are let into it on this car (162430)", (0, .72, -.12), 4, [(91, "13"), (91, "10"), (91, "12")])
    yield from pair("parcel-shelf-end", "End of the parcel shelf and panel for the boot lid's hinge", "Extremo de panel portapaquetes y panel de bisagra de baúl", join(shelf_end(), hinge_panel()), STEEL, "drawing",
                    seen + ", between shelf, side panel and wheel arch", (.22, .60, -.18), 4, ([(91, "14"), (91, "15")], [(91, "14"), (91, "15")]))
    yield Part("backrest-panel", "Board behind the rear backrest", "Panel base de respaldo trasero", backrest(), BOARD, "drawing", "Hidden behind the seat; outline from the catalogue's drawing, between floor and parcel shelf", (0, .50, .22), 2, [(91, "16")])
    brace, arm = shelf_brace(), rear_arm()
    yield Part("parcel-shelf-braces", "Braces of the parcel shelf", "Tirantes de panel portapaquetes", join(brace, mirrored(brace)), STEEL, "drawing", "Hidden behind the seat; from the catalogue's drawing", (0, .46, .34), 1, [(91, "17"), (91, "18")])
    yield from pair("quarter-inner-panel", "Inner panel under the rear side window", "Panel interior trasero", quarter_panel(), STEEL, "drawing", seen + ", between trim, wheel arch and window", (.42, .24, -.10), 5, ([(82, "16")], [(82, "16")]))
    yield from pair("quarter-inner-braces", "Channel and strut from the door post to the wheel arch", "Refuerzos de pilar a pasarrueda", join(quarter_rail(), pillar_strut()), STEEL, "drawing", seen, (.58, .12, 0), 6,
                    ([(82, "17"), (82, "18")], [(82, "17"), (82, "18")]), "wings-arches")
    yield Part("rear-beam", "Inner panel across the rear end of the boot floor", "Travesaño de panel de piso trasero", rear_beam(), STEEL, "drawing", "Form from the pressing sold for the Cortina (C3F14) and the catalogue's drawing; hidden behind the rear skirt", (0, -.10, -.62), 4, [(21, "11")])
    yield Part("rear-bumper-arms", "Arms of the rear bumper", "Brazos de paragolpe trasero", join(arm, mirrored(arm)), STEEL, "scan", "Where they come through the skirt in two photos, within 20 mm; form from the catalogue's drawing", (0, -.06, -.80), 2, [(99, "21"), (99, "9"), (99, "20"), (99, "10")])
    tyre, rim = spare_wheel()
    yield Part("spare-tyre", "Spare tyre", "Cubierta de auxilio", tyre, "tyre rubber", "estimated", "The boot was not photographed; size as the tyres on the road, plain tread", (0, .42, -.95), 2, [(163, "12")], "spare-wheel")
    yield Part("spare-wheel", "Spare wheel", "Llanta de auxilio", rim, ALLOY, "estimated", "The boot was not photographed; Ford lists five alloy wheels for the GT from 1981, so it is drawn like the four on the road", (0, .20, -.95), 3, [(163, "1")], "spare-wheel")
    yield Part("spare-wheel-bracket", "Bracket, plate and bolt of the spare wheel", "Soporte, retén y bulón de rueda de auxilio", wheel_bracket(), "zinc plated steel", "drawing", "Form from the catalogue's drawings; not seen in any photo", (0, .64, -.95), 1, [(21, "20"), (163, "13"), (163, "14")])
    yield Part("jack", "Jack with its bracket and clamp", "Crique con soporte y fijación", jack(), "steel", "drawing", "Not seen in any photo. Form, place and lean from Ford's view of the boot; the clamp is the one used from 1981", (-.60, .30, -.45), 1,
               [(163, "7"), (163, "17"), (163, "18"), (163, "15"), (163, "10"), (21, "19")])
    yield Part("wheel-wrench", "Wheel wrench with its clips", "Llave de ruedas y retenes", wheel_wrench(), "steel", "drawing", "Not seen in any photo; form and place from Ford's view of the boot", (-.60, .10, -.30), 1, [(163, "8"), (163, "21"), (163, "19")])
    yield from pair("door-drains", "Rubber flaps of the door's drain slots", "Desagües de puerta", door_drains(), RUBBER, "drawing", "Form from the catalogue's drawing; the slots don't show in the photos, their places are estimated", (.70, -.05, 0), 3, ([(63, "23")], [(63, "23")]))
    yield Part("windscreen-seal", "Windscreen seal", "Burlete de parabrisas", window_seal("windscreen"), RUBBER, "scan", "Follows the opening traced in three photos; section from the catalogue", (0, .44, .50), 5, [(43, "2")], "window-seals")
    yield Part("rear-window-seal", "Rear window seal", "Burlete de luneta", window_seal("rear-window"), RUBBER, "scan", "Follows the opening traced in four photos; section from the catalogue", (0, .56, -.28), 5, [(91, "2")], "window-seals")
    yield from pair("rear-side-window-seal", "Rear side window seal", "Burlete de ventilete", window_seal("rear-side-window-left"), RUBBER, "scan", "Follows the opening traced in three photos; section from the catalogue", (.36, .08, 0), 5, ([(88, "3")], [(88, "3")]), "window-seals")
