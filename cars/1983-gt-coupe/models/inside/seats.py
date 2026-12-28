"""Front seats, rear bench and the shelf behind it. The seats are covered in black vinyl with quilted panels sewn in red.
Both front seats are the same but for the lever; their shapes are drawn around x = 0 and set in place."""
import math

import numpy as np

import measurements as M
from console import floor_y
from part import Part
from shapes import (Frame, Mesh, area, box, curve, cylinder, ease, flat_distance, grown, hexagon, hull, join, merge, outline, plate, rect, rod, round_corners, skin, smooth, soft_max, sweep, tube, turned, unit, vec)

STITCH, GAP = 6.0, 2.4                                          # a stitch of the red thread and the space to the next one


# --- Quilting ----------------------------------------------------------------------------------------------------------------
def to_thread(p, q, size):
    """Distance to the nearest sewn line of the diamonds; lines cross at (0, 0)."""
    a, b = size
    scale = 1 / math.hypot(1 / a, 1 / b)
    d = [np.abs((v + 1) % 2 - 1) * scale for v in (p / a + q / b, p / a - q / b)]
    return np.minimum(*d)


def quilted(p, q, size, inside):
    """How far the surface stands out: cushions between the threads, a groove along them. inside: distance into the panel."""
    d = to_thread(p, q, size)
    puff = 4.2 * (1 - np.exp(-(d / 8.5) ** 2)) - 3.4
    return puff * ease(inside / 7) - 3.2 * np.exp(-(inside / 5) ** 2)


def two_halves(u, s, lattice, inside):
    """Quilting of the bench, of which each half has its own diamonds."""
    return np.where(u > 0, *(quilted(np.abs(u) - p, s - q, (a, b), np.maximum(inside, 0)) for a, b, p, q in (lattice[1], lattice[-1])))


def threads(size, low, high, inside, surface):
    """The stitches of a quilted panel as short flat strips just above the surface.

    low, high: the box to look in, in the panel's own two directions; surface(p, q) gives points and normals.
    """
    a, b = size
    out = []
    for sign in (1, -1):
        way = unit(vec(a, -sign * b))
        reach = np.abs(np.array([low, high])).max(0)
        n = int(math.ceil((reach[0] / a + reach[1] / b) / 2)) + 1
        for k in range(-n, n + 1):
            start = vec(0, sign * 2 * k * b)                    # where the line p/a + sign q/b = 2k crosses p = 0
            t = np.arange(-900, 900, STITCH + GAP) + (k % 2) * 3
            ends = np.stack([start + (t + e)[:, None] * way for e in (0, STITCH)], 1)
            middle = ends.mean(1)
            keep = np.all((middle > low) & (middle < high), 1)
            keep[keep] = inside(*middle[keep].T) > 2.5
            if keep.any():
                out.append(ends[keep])
    ends = np.vstack(out)
    p, n = surface(ends.reshape(-1, 2)[:, 0], ends.reshape(-1, 2)[:, 1])
    p, n = p.reshape(-1, 2, 3) + .9 * n.reshape(-1, 2, 3), n.reshape(-1, 2, 3)
    along = unit(p[:, 1] - p[:, 0])
    across = unit(np.cross(n.mean(1), along)) * .7
    corners = np.stack([p[:, 0] - across, p[:, 1] - across, p[:, 1] + across, p[:, 0] + across], 1)
    index = np.arange(len(corners))[:, None] * 4
    faces = np.vstack([index + [0, 1, 2], index + [0, 2, 3]])
    normals = np.repeat(n.mean(1), 4, 0)
    turn = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    if (turn * n.mean(1)).sum() < 0:
        faces = faces[:, ::-1]
    return Mesh(corners.reshape(-1, 3), faces, unit(normals))


def lifted(field, frame, height, e=2.):
    """surface(p, q) for a panel seen in a frame: points on the field's surface above (p, q), and which way it faces."""
    def surface(p, q):
        h = np.broadcast_to(np.asarray(height(p, q), float), p.shape).copy()
        points = lambda h_: frame(np.c_[p, q, h_])
        for _ in range(6):
            h -= np.clip(field(points(h)), -10, 10)
        at = points(h)
        slope = np.stack([field(at + np.eye(3)[k] * e) - field(at - np.eye(3)[k] * e) for k in range(3)], 1)
        return at, unit(slope)
    return surface


# --- Front seat: backrest ---------------------------------------------------------------------------------------------------------
_lean = math.radians(M.BACK_LEAN)
BACK = Frame((0, *M.BACK_FOOT), y=(0, math.cos(_lean), -math.sin(_lean)), z=(0, math.sin(_lean), math.cos(_lean)))       # x sideways, y up along it, z forward
half, seam, bolster, middle, rear, rear_side, panel = (curve(v) for v in (M.BACK_HALF, M.BACK_SEAM, M.BACK_BOLSTER, M.BACK_MIDDLE, M.BACK_REAR, M.BACK_REAR_SIDE, M.BACK_QUILT))
BACK_PHASE = M.QUILT_BACK_AT
S0, S1 = M.BACK_QUILT[0][0], M.BACK_QUILT[-1][0]


a_notch = flat_distance([(-274, 588), (-246, 595), (-196, 472), (-150, 400), (-150, 300), (-300, 300), (-300, 400), (-252, 462)])           # (z, y) the arm and what is below it


def back_inside(u, s):
    return np.minimum(panel(s) - np.abs(u), np.minimum(s - S0, S1 - s))


def back_front(u, s):
    """The front of a backrest: a panel between two side cushions."""
    a, w, q = np.abs(u), half(s), panel(s)
    crest = q + .56 * (w - q)
    m, b, e = middle(s), bolster(s), seam(s)
    up = m + (b - m) * ease((a - q + 4) / (crest - q + 4))
    down = b - (b - e) * np.clip((a - crest) / (w - crest), 0, 1.3) ** 2
    out = np.where(a < crest, up, down)
    groove = 3.5 * np.exp(-((a - q) / 4.5) ** 2) * ease((400 - s) / 30)            # seams beside and above the quilted panel
    return out - groove


def backrest_field(p):
    u, s, t = BACK.local(p).T
    a, w = np.abs(u), half(s)
    inside = back_inside(u, s)
    front = back_front(u, s) + np.where(inside > 0, quilted(u, s - BACK_PHASE, M.QUILT_BACK, np.maximum(inside, 0)), 0)
    back = rear(s) + (rear_side(s) - rear(s)) * ease((a - 165) / 92)
    pocket = 13 * ease((195 - a) / 14) * ease((s - 168) / 26) * ease((322 - s) / 5)            # the map pocket
    r = M.BACK_CORNER
    outline_ = np.hypot(np.maximum(a - w + r, 0), np.maximum(s - M.BACK_TOP + r, 0)) - r
    outline_ = np.where((a > w - r) & (s > M.BACK_TOP - r), outline_, np.maximum(a - w, s - M.BACK_TOP))
    body = soft_max((t - front) * .88, outline_, 13)
    body = soft_max(body, back - pocket - t, 34)
    low, at, rise = M.BACK_FOOT_LOW
    body = soft_max(body, low + rise * (at - t) - s, 26)
    return soft_max(body, -np.maximum(a_notch(p[:, [2, 1]]) - 5, M.SEAT_ARM_X - 6 - a), 6)               # room for the arms of the hinges


def backrest():
    return skin(backrest_field, (-272, 440, -440), (272, 975, -95), 3., 24000)


def backrest_thread():
    surface = lifted(backrest_field, BACK, lambda u, s: back_front(u, s))
    return threads(M.QUILT_BACK, vec(-140, S0 - BACK_PHASE), vec(140, S1 - BACK_PHASE), lambda u, q: back_inside(u, q + BACK_PHASE), lambda u, q: surface(u, q + BACK_PHASE))


# --- Front seat: cushion ----------------------------------------------------------------------------------------------------------------
FLAT = Frame((0, 0, 0), x=(-1, 0, 0), y=(0, 0, 1))              # seen from above: x sideways, y forward, z up
c_bolster, c_middle, c_seam, c_panel, c_half, c_tuck = (curve(v) for v in (M.CUSHION_BOLSTER, M.CUSHION_MIDDLE, M.CUSHION_SEAM, M.CUSHION_QUILT, M.CUSHION_HALF, M.CUSHION_TUCK))
CUSHION_PHASE = M.QUILT_CUSHION_AT
Z0, Z1 = M.CUSHION_QUILT[0][0], M.CUSHION_QUILT[-1][0]


def cushion_plan():
    """The seam round the cushion seen from above, as (u, z) from the rear over the driver's right hand side to the front and back."""
    (z0, _), (z1, wide) = M.CUSHION_HALF[0], M.CUSHION_HALF[-1]
    front, power = M.CUSHION_FRONT
    z = np.linspace(z0, z1, 16)
    t = np.linspace(0, np.pi / 2, 13)[1:]
    side = np.vstack([np.c_[c_half(z), z], np.c_[wide * np.cos(t) ** (2 / power), z1 + (front - z1) * np.sin(t) ** (2 / power)]])
    return np.vstack([side, (side * [-1, 1])[-2::-1]])


c_plan = cushion_plan()
c_edge, c_wide = flat_distance(c_plan), lambda z, side=c_plan[c_plan[:, 0] > .5]: np.interp(z, side[:, 1], side[:, 0])            # distance to that seam, and its half width


def cushion_inside(u, z):
    return np.minimum(c_panel(z) - np.abs(u), np.minimum(z - Z0, Z1 - z))


def cushion_top(u, z, edge=None):
    """Height of its upper side: a flat panel, side cushions that rise towards the edge, and a plain front that falls to it."""
    a, q = np.abs(u), c_panel(z) * np.interp(z, [90, 150, 230], [1, 1.1, 1])
    edge = c_edge(np.c_[u, z]) if edge is None else edge
    half = c_wide(z)
    crest = q + M.CUSHION_CREST * np.maximum(half - q, 10)
    m, b, e = c_middle(z), c_bolster(z), c_seam(z)
    out = np.where(a < crest, m + (b - m) * ease((a - q + 4) / (crest - q + 4)), b - (b - e) * np.clip(1 + edge / np.maximum(half - crest, 20), 0, 1.4) ** 2)
    high = np.maximum(m, b)
    out = np.minimum(out, high - (high - e) * np.clip(1 + edge / 60, 0, 1.4) ** 2)
    groove = lambda d: 3.5 * np.exp(-(d / 4.5) ** 2)
    return out - groove(a - q) * ease((215 - z) / 30) - groove(z - Z1) * ease((q - a) / 6) - .7 * groove(a - crest) * ease((170 - z) / 30)


def cushion_field(p, tunnel=False):
    """tunnel: hollowed below its inner side, as the driver's seat stands over the edge of the tunnel."""
    u, y, z = p.T
    edge = c_edge(np.c_[u, z])
    inside = cushion_inside(u, z)
    top = cushion_top(u, z, edge) + np.where(inside > 0, quilted(u, z - CUSHION_PHASE, M.QUILT_CUSHION, np.maximum(inside, 0)), 0)
    side = edge + c_tuck(np.maximum(c_seam(z) - y, 0))                                                    # drawn in below the seam
    body = soft_max((y - top) * .9, side * .95, 16)
    body = soft_max(body, M.CUSHION_LOW - y, 8)
    if tunnel:
        x0, y0, z0 = M.SEAT_PLACES["left"]["cushion"]
        body = np.where(u < 0, soft_max(body, floor_y(x0 + u, z0 + z) + 5 - y0 - y, 6), body)
    return body


def cushion(s):
    made = skin(lambda p: cushion_field(p, True), (-312, 380, -204), (312, 552, 296), 3., 24000)
    return made if s > 0 else made.mirrored()


def cushion_thread():
    surface = lifted(cushion_field, FLAT, lambda u, z: cushion_top(-u, z))
    return threads(M.QUILT_CUSHION, vec(-168, Z0 - CUSHION_PHASE), vec(168, Z1 - CUSHION_PHASE), lambda u, q: cushion_inside(u, q + CUSHION_PHASE), lambda u, q: surface(u, q + CUSHION_PHASE))


# --- Headrest ----------------------------------------------------------------------------------------------------------------------------
h_rear, h_split, h_front, h_half = (curve(v) for v in (M.HEADREST_REAR, M.HEADREST_SPLIT, M.HEADREST_FRONT, M.HEADREST_HALF))


def headrest_field(p):
    """A shell with a recess in its back, and a pad on its front."""
    rw, r0, r1, deep = M.HEADREST_RECESS
    low_shell, low_pad = M.HEADREST_LOW
    u, y, z = p.T
    a, w = np.abs(u), h_half(y)
    lean = .93
    shell = soft_max((a - w) * lean, h_rear(y) - z, 34)
    shell = soft_max(shell, z - h_split(y) + 1.2, 12)
    shell = soft_max(shell, np.maximum(low_shell + .28 * np.clip(z + 424, 0, 90) - y, y - M.HEADREST_TOP), 8)
    recess = soft_max(np.maximum(a - rw, np.maximum(r0 - y, y - r1)), z - h_rear(y) - deep, 5)
    shell = soft_max(shell, -recess, 4)
    pad = soft_max((a - w + 5) * lean, z - h_front(y), 44)
    pad = soft_max(pad, h_split(y) + 1.2 - z, 22)
    pad = soft_max(pad, np.maximum(low_pad - y, y - M.HEADREST_TOP + 5), 24)
    return np.minimum(shell, pad)


def headrest():
    return skin(headrest_field, (-147, 902, -440), (147, 1170, -262), 2.5, 9000)


def headrest_with_posts():
    return merge(headrest(), headrest_posts(), crease=60)


def headrest_posts():
    """The two posts on which it stands, in their sleeves in the backrest."""
    out = []
    for s in (-1, 1):
        foot, head = BACK(vec(s * 62, 300, -48)), vec(s * 62, 1010, -368)
        out.append(rod(foot, head, 6, 14))
        out.append(rod(BACK(vec(s * 62, 330, -48)), BACK(vec(s * 62, 470, -48)), 8.6, 14))
    return merge(*out)


# --- Frame ---------------------------------------------------------------------------------------------------------------------------------
def hinge_side(s):
    """One side of the hinge between cushion and backrest: the arm, its cover and the rail it is bolted to. s: 1 the outer one, with the lever, -1 the inner one."""
    x = s * M.SEAT_ARM_X
    flat = lambda shape, a, b: Frame((x, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(shape, min(-s * a, -s * b), max(-s * a, -s * b)))            # drawn from the side, z along the car
    side = lambda points, r: outline([(z, y) for y, z in points] if area([(z, y) for y, z in points]) > 0 else [(z, y) for y, z in points][::-1], r)
    f = Frame((x - s, 0, 0), x=(0, 0, -s), y=(0, 1, 0))                                                 # looks at this side from outside
    cover = [(-s * z, y) for y, z in M.SEAT_HINGE_COVER]
    cover = cover if area(cover) > 0 else cover[::-1]
    solids = [flat(side(M.SEAT_ARM, 5), 0, 4), f.put(plate(outline(cover, 10), 0, 9.5, 4)), f.put(plate(grown(outline(cover, 10), -13), 8, 13, 3))]
    for y, z in M.SEAT_ARM_BOLTS:
        solids.append(Frame((x + s * 4, y, z), z=(s, 0, 0)).put(join(cylinder(11, 0, 1.8, 22), cylinder(7.4, 1, 6.5, 18, 1.2) - cylinder(3.4, 3, 8, 6))))
    (y0, y1), (z0, z1) = M.SEAT_FRAME["y"], M.SEAT_FRAME["z"]
    if s > 0:
        solids += [flat(rect(z0, z1, y0, y1, 6), -1, 2), box(x - 26, x + 1, y1 - 3, y1, z0, z1)]
        solids += [Frame((x + 2, y, z), z=(1, 0, 0)).put(cylinder(8, 0, 4, 18, 1.2)) for y, z in M.SEAT_FRAME["bolts"]]
        lever = sweep(round_corners([(-2.5, -6), (2.5, -6), (2.5, 6), (-2.5, 6)], 2, 2), smooth([(x + 8, y, z) for y, z in M.SEAT_LEVER], 8), hint=(0, 1, 0))
        y, z, high, long = M.SEAT_KNOB
        knob = Frame((x + 12, y, z), x=(0, -.35, .94), y=(0, .94, .35)).put(plate(outline([(-long, -high * .5), (-long * .4, -high), (long, -high), (long, high), (-long * .5, high * .8)], 6), -8, 8, 4, 4))
        return [join(*solids), lever, knob]
    solids += [box(x + 26, x + 30, y1 - 26, y1, z0 - 30, 60), box(x, x + 28, y1 - 12, y1 - 2, z0 - 30, z0 - 14)]
    return [join(*solids)]


def hinges(side):
    parts = [*hinge_side(1), *hinge_side(-1), rod((-M.SEAT_ARM_X, 402, -212), (M.SEAT_ARM_X, 402, -212), 7, 14)]
    made = merge(*parts)
    return made if side > 0 else made.mirrored()


def rails(side):
    """Two rails with their feet, the bar that joins their locks, and the lever under the front edge."""
    middle = abs(M.SEAT_PLACES["left" if side > 0 else "right"]["cushion"][0])
    x, (y0, y1), (z0, z1) = M.SEAT_RAILS["x"], M.SEAT_RAILS["y"], M.SEAT_RAILS["z"]
    out = []
    for s in (-1, 1):
        low = [(-15, 0), (15, 0), (15, 12), (8, 12), (8, 9), (12, 9), (12, 3), (-12, 3), (-12, 9), (-8, 9), (-8, 12), (-15, 12)]
        high = [(-6, 6), (6, 6), (6, 24), (17, 24), (17, 27), (-17, 27), (-17, 24), (-6, 24)]
        f = lambda z: Frame((s * x, y0, z), x=(1, 0, 0), y=(0, 1, 0))
        out += [f(z0).put(plate(outline(low), 0, z1 - z0)), f(z0 + 46).put(plate(outline(high), 0, 396))]
        for z in (z0 + 10, z1 - 60):
            ground = floor_y(np.abs(np.array([-20, 0, 20]) + s * x + middle), np.array([z, z + 25, z + 50])[:, None]).max() + 15      # the inner rail stands on the side of the tunnel
            out.append(hull(box(s * x - 16, s * x + 16, y0 - 2, y0, z, z + 50), box(s * x - 20, s * x + 20, ground - 1, ground + 1, z - 2, z + 52)))
            out.append(Frame((s * x, y0 + 3, z + 25), z=(0, 1, 0)).put(hexagon(13, 0, 5)))
        out += [box(s * x - 13, s * x + 13, y1 - 6, M.CUSHION_LOW + 2, z, z + 34) for z in (z0 + 70, z0 + 380)]                 # blocks under the cushion
    y = y0 + 22
    bar = tube(smooth([(-x, y, 96), (-x, y, 170), (-x + 40, y - 2, 214), (0, y - 3, 222), (x - 40, y - 2, 214), (x, y, 170), (x, y, 96)], 14), 5, 10)
    knob = box(-24, 24, y - 10, y + 5, 218, 250, 4)
    made = merge(*out, bar, knob)
    return made if side > 0 else made.mirrored()


# --- Rear bench -------------------------------------------------------------------------------------------------------------------------------
_b = math.radians(M.BENCH_BACK_LEAN)
BENCH = Frame((M.BENCH_X, *M.BENCH_BACK_FOOT), y=(0, math.cos(_b), -math.sin(_b)), z=(0, math.sin(_b), math.cos(_b)))
Q = M.BENCH_QUILT
b_inner, b_outer, b_centre, b_belly, b_side = (curve(v) for v in (Q["inner"], Q["outer"], M.BENCH_CENTRE, M.BENCH_BACK_BELLY, M.BENCH_BACK_SIDE))


def clear_of_wheels(p):
    """Positive where the wheel houses are."""
    y, z, r, x = M.WHEEL_HOUSE
    return np.minimum(r + 6 - np.hypot(p[:, 1] - y, p[:, 2] - z), np.abs(p[:, 0]) - x + 6)


def bench_inside(u, s):
    a = np.abs(u)
    return np.minimum(np.minimum(a - b_inner(s), b_outer(s) - a), np.minimum(s - Q["s"][0], Q["s"][1] - s))


def bench_front(u, s):
    """The front of the backrest: a middle panel with two strips beside it, quilted panels, side cushions, a plain band on top."""
    a = np.abs(u)
    centre, inner, outer = b_centre(s), b_inner(s), b_outer(s)
    out = b_belly(s) + 19 * ease((centre + 6 - a) / 30) * ease((530 - s) / 200)
    strip = np.clip((a - centre) / np.maximum(inner - centre, 4), 0, 1)
    out = out + 9 * np.sin(np.pi * strip) * (a > centre) * (a < inner) * ease((455 - s) / 60)
    side = np.clip((a - outer) / np.maximum(M.BENCH_HALF - outer, 10), 0, 1)
    out = out + b_side(s) * np.sin(np.pi * np.clip(side, 0, 1) ** .8) ** .8
    out = out + 9 * ease((s - 470) / 40) * ease((a - centre) / 20)
    for d in (a - centre, a - inner, a - outer):
        out = out - 3.6 * np.exp(-(d / 4.5) ** 2) * ease((560 - s) / 40)
    for at, wide in ((Q["s"][0], 1), (Q["s"][1], 1)):
        out = out - 3.6 * np.exp(-((s - at) / 4.5) ** 2) * ease((a - inner + 4) / 6) * ease((M.BENCH_HALF - 14 - a) / 10)
    return out


def bench_quilt(u, s):
    inside = bench_inside(u, s)
    return np.where(inside > 0, two_halves(u, s, M.QUILT_BENCH_BACK, inside), 0)


def bench_back_field(p):
    u, s, t = BENCH.local(p).T
    a, r = np.abs(u), 110.
    front = bench_front(u, s) + bench_quilt(u, s)
    w = M.BENCH_HALF
    outline_ = np.hypot(np.maximum(a - w + r, 0), np.maximum(s - M.BENCH_BACK_TOP + r, 0)) - r
    outline_ = np.where((a > w - r) & (s > M.BENCH_BACK_TOP - r), outline_, np.maximum(a - w, s - M.BENCH_BACK_TOP))
    body = soft_max(t - front, outline_, 26)
    body = soft_max(body, -88 + .06 * (s - 300) * (s > 300) - t, 14)
    body = soft_max(soft_max(body, -9 - s, 18), (8 - s - t) * .7 - 24, 12)           # its lower rear edge is cut off above the axle's arms
    return soft_max(body, clear_of_wheels(p), 8)


def bench_back():
    return skin(bench_back_field, (-672, 424, -1220), (646, 1032, -890), 3.5, 36000)


def bench_back_thread():
    surface = lifted(bench_back_field, BENCH, lambda u, s: bench_front(u, s))
    out = []
    for side, (a, b, p0, q0) in M.QUILT_BENCH_BACK.items():
        out.append(threads((a, b), vec(140 - p0, Q["s"][0] - q0), vec(570 - p0, Q["s"][1] - q0), lambda p, q: bench_inside(p + p0, q + q0), lambda p, q: surface(side * (p + p0), q + q0)))
    return merge(*out)


_c = math.radians(M.BENCH_SEAT[2])
SEAT = Frame((M.BENCH_X, M.BENCH_SEAT[0], M.BENCH_SEAT[1]), x=(-1, 0, 0), y=(0, math.sin(_c), math.cos(_c)))            # x sideways, y forward and up along the cushion, z out of it
SQ = M.BENCH_SEAT_QUILT
along = lambda z: (z - M.BENCH_SEAT[1]) / math.cos(_c)
s_inner, s_outer, s_centre = (curve([(along(z), w) for z, w in v]) for v in (SQ["inner"], SQ["outer"], M.BENCH_SEAT_CENTRE))
S_FROM, S_TO = along(SQ["z"][0]), along(SQ["z"][1])
_edge = SEAT.local(vec(M.BENCH_X, *M.BENCH_EDGE))
_nose = SEAT.local(vec(M.BENCH_X, *M.BENCH_NOSE))


b_low, b_middle = curve(M.BENCH_LOW), curve(M.BENCH_LOW_MIDDLE)


def bench_seat_inside(u, s):
    a = np.abs(u)
    return np.minimum(np.minimum(a - s_inner(s), s_outer(s) - a), np.minimum(s - S_FROM, S_TO - s))


def bench_seat_top(u, s):
    a = np.abs(u)
    centre, inner, outer = s_centre(s), s_inner(s), s_outer(s)
    out = 9 * ease((centre + 4 - a) / 26)
    strip = np.clip((a - centre) / np.maximum(inner - centre, 4), 0, 1)
    out = out + 6 * np.sin(np.pi * strip) * (a > centre) * (a < inner)
    side = np.clip((a - outer) / np.maximum(M.BENCH_HALF - outer, 10), 0, 1)
    out = out + np.interp(s, [0, 160, 300, 440], [19, 32, 30, 14]) * np.sin(np.pi * side ** .8) ** .8
    out = out + 8 * ease((s - S_TO) / 36) * ease((a - centre) / 16)
    out = out + (_edge[2] + 4) * ease((s - S_TO - 60) / (_edge[1] - S_TO - 66)) ** 1.6
    for d in (a - centre, a - inner, a - outer):
        out = out - 3.4 * np.exp(-(d / 4.5) ** 2) * ease((_edge[1] - 30 - s) / 30)
    out = out - 3.4 * np.exp(-((s - S_TO) / 4.5) ** 2) * ease((a - inner + 4) / 6)
    return out - 4 * np.exp(-((s - _edge[1]) / 4.5) ** 2)


def bench_seat_field(p):
    u, s, t = SEAT.local(p).T
    a = np.abs(u)
    inside = bench_seat_inside(u, s)
    top = bench_seat_top(u, s) + np.where(inside > 0, two_halves(u, s, M.QUILT_BENCH_SEAT, inside), 0)
    y, z = p[:, 1], p[:, 2]
    r = 90.
    front = M.BENCH_NOSE[1] - .10 * np.maximum(M.BENCH_NOSE[0] - y, 0)
    corner = np.hypot(np.maximum(a - M.BENCH_HALF + r, 0), np.maximum(z - front + r, 0)) - r
    side = np.where((a > M.BENCH_HALF - r) & (z > front - r), corner, np.maximum(a - M.BENCH_HALF, z - front))
    body = soft_max(t - top, side, 26)
    body = soft_max(body, -s + 2, 14)
    d = np.abs(p[:, 0])
    at, half, z_mount, y_mount, least = M.BENCH_LOW_MOUNT
    y_mount = np.minimum(y_mount, M.BENCH_SEAT[0] + (z - M.BENCH_SEAT[1]) * math.tan(_c) - least)
    low = np.maximum(np.maximum(b_low(z), b_middle(d)), np.where((np.abs(d - at) < half) & (z < z_mount), y_mount, 0))
    low = np.maximum(low, np.where(z > -600, floor_y(p[:, 0], np.maximum(z, -590)) + 8, 0))
    body = soft_max(body, low - y, 10)
    return soft_max(body, clear_of_wheels(p), 8)


def bench_seat():
    return skin(bench_seat_field, (-672, 284, -972), (646, 640, -470), 3.5, 32000)


def bench_seat_thread():
    surface = lifted(bench_seat_field, SEAT, lambda u, s: bench_seat_top(u, s))
    out = []
    for side, (a, b, p0, q0) in M.QUILT_BENCH_SEAT.items():
        out.append(threads((a, b), vec(170 - p0, S_FROM - q0), vec(570 - p0, S_TO - q0), lambda p, q: bench_seat_inside(p + p0, q + q0), lambda p, q: surface(side * (p + p0), q + q0)))
    return merge(*out)


# --- Shelf -------------------------------------------------------------------------------------------------------------------------------------
def shelf():
    """The shelf behind the bench with its two round speakers."""
    (y0, y1), (z0, z1), (w0, w1) = M.SHELF["y"], M.SHELF["z"], M.SHELF["half"]
    way = unit(vec(0, y1 - y0, z1 - z0))
    f = Frame((M.BENCH_X * 0, y0, z0), x=(1, 0, 0), y=way)                                                        # y to the rear, z up
    f = f if f.axes[1, 2] > 0 else Frame((0, y0, z0), x=(-1, 0, 0), y=way)
    long = math.hypot(y1 - y0, z1 - z0)
    x, z, r = M.SHELF_SPEAKERS
    at = (z0 - z) / abs(way[2])
    board = plate(outline([(-w0, 0), (w0, 0), (w1, long * .55), (w1 - 20, long), (-w1 + 20, long), (-w1, long * .55)], (30, 30, 60, 30, 30, 60)), -7, 0, 2)
    speakers = []
    for s in (-1, 1):
        ring = turned([(r - 14, 0), (r, 0), (r - 1, 7), (r - 6, 12), (r - 12, 10), (r - 14, 4)], 40)
        cone = turned([(0, 2), (18, 4), (20, 1), (r - 14, 5), (r - 13, 3), (20, -2), (0, -1)], 32)
        bars = [box(-r + 8, r - 8, -2, 2, 7, 11).rotate((0, 0, k)) for k in (0, 60, 120)]
        speakers.append(join(ring, cone, *bars, cylinder(14, 6, 14, 24, 3)).translate((s * x, at, 0)))
    return f.put(merge(board, *speakers))


def parts():
    see = "shape and place fitted to its outlines and seams in five to nine photos, 1 to 4 mm; new vinyl cover, quilted"
    for side, es, s in (("left", "izquierdo", 1), ("right", "derecho", -1)):
        on_cushion, on_backrest, on_headrest = (Frame(M.SEAT_PLACES[side][k], x=(1, 0, 0), y=(0, 1, 0)) for k in ("cushion", "backrest", "headrest"))
        who = "driver's" if s > 0 else "passenger's"
        yield Part(f"front-headrest-{side}", f"Headrest, {side}", f"Apoyacabeza {es}", headrest_with_posts, "black leather", "scan", see.replace(", quilted", ""), [(113, "29"), (113, "30"), (113, "36")], id="front-headrest", place=on_headrest, crease=60)
        yield Part(f"front-seat-backrest-{side}", f"Backrest of the {who} seat", f"Respaldo de asiento delantero {es}", backrest, "black leather", "scan", see, [(113, "15"), (113, "14")], id="front-seat-backrest", place=on_backrest, crease=60)
        yield Part(f"front-seat-backrest-stitching-{side}", f"Red stitching of the {who} backrest", f"Costura roja del respaldo {es}", backrest_thread, "red thread", "scan", "distance between the lines measured, 3 mm; how they lie on this panel is estimated", id="seat-stitching", place=on_backrest)
        yield Part(f"front-seat-cushion-{side}", f"Cushion of the {who} seat", f"Almohadón de asiento delantero {es}", cushion(s), "black leather", "scan", see, [(113, "15"), (113, "14")], id="front-seat-cushion", place=on_cushion, crease=60)
        yield Part(f"front-seat-cushion-stitching-{side}", f"Red stitching of the {who} cushion", f"Costura roja del almohadón {es}", cushion_thread, "red thread", "scan", "crossings of the threads measured in three photos on each seat, 3 mm", id="seat-stitching", place=on_cushion)
        yield Part(f"front-seat-hinges-{side}", f"Reclining hinges and lever of the {who} seat", f"Mecanismo de reclinación de asiento {es}", hinges(s), "black painted steel", "scan", "outer side measured on the passenger's seat in photo 162342, the inner one on the driver's in three photos, 5 mm; taken to be alike",
                   [(113, "9" if s > 0 else "7"), (113, "10" if s > 0 else "8"), (113, "13")], id="front-seat-hinges", place=on_backrest)
        yield Part(f"front-seat-rails-{side}", f"Rails of the {who} seat", f"Correderas de asiento {es}", rails(s), "steel", "drawing", "front end of the driver's inner rail seen in three photos, 20 mm; the rest from the drawing", [(113, "1"), (113, "2"), (113, "6")], id="front-seat-rails", place=on_cushion)
    wide = "measured in six photos and on the stereo reconstruction, 4 mm; new vinyl cover, quilted"
    yield Part("rear-seat-cushion", "Rear bench cushion", "Almohadón de asiento trasero", bench_seat(), "black leather", "scan", wide, [(113, "17"), (113, "14")], crease=60)
    yield Part("rear-seat-cushion-stitching", "Red stitching of the rear cushion", "Costura roja del almohadón trasero", bench_seat_thread(), "red thread", "scan", "fitted to the thread in photo 162439, 2 mm", id="seat-stitching")
    yield Part("rear-seat-backrest", "Rear bench backrest", "Respaldo de asiento trasero", bench_back(), "black leather", "scan", wide, [(113, "16"), (113, "14")], crease=60)
    yield Part("rear-seat-backrest-stitching", "Red stitching of the rear backrest", "Costura roja del respaldo trasero", bench_back_thread(), "red thread", "scan", "fitted to the thread in photos 162411, 162413 and 162435, 2 mm", id="seat-stitching")
    yield Part("rear-shelf", "Rear shelf with speakers", "Bandeja portapaquetes con parlantes", shelf(), "black board", "estimated", "only the speakers show, in photo 162430, 30 mm; they aren't original", [(91, "5"), (91, "13")])
