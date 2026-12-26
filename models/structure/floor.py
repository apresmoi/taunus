"""The floor from the pedals to the tail: front pans, tunnel, floor under the rear seat, boot floor with the spare wheel's well, and what stands on it.

under(x, z) is the underside of the finished floor; the rails and crossmembers are built against it.
"""
import numpy as np

import measurements as M
from part import Part, pair
from sheet import UPRIGHT, box, cut, field, in_capsule, in_circle, in_rect, join, lighter, line, loft, mirrored, rect, rod, skin, slab, slot, spread, step, turned, unit

STEEL, RUBBER = "painted steel", "rubber"
edge_rise = line(M.FLOOR_EDGE)
floor_y, seat_y = line(M.FLOOR_Y), line(M.SEAT_FLOOR_Y + M.KICK[1:])
crest, foot = line([(z, y) for z, y, _ in M.TUNNEL]), line([(z, w) for z, _, w in M.TUNNEL])
rail_in, rail_out = line([(z, a) for z, a, *_ in M.CENTRE_RAIL]), line([(z, b) for z, _, b, _ in M.CENTRE_RAIL])
rear_floor = line([(r[0], r[4]) for r in M.REAR_RAIL])
wall_x, platform_out = line(M.PLATFORM_X), line(M.PLATFORM_OUT)
UP = (0, 1, 0)


# --- heights ------------------------------------------------------------------------------------------------------------
mid_side, front_side = line(M.TUNNEL_SIDE_MID), line(M.TUNNEL_SIDE)


def tunnel_share(u, z):
    """Share of the tunnel's height at the share u of its foot's width: behind the seats nearly an ellipse, over the gearbox with sloping sides."""
    u, z = np.broadcast_arrays(np.clip(np.abs(u), 0, 1), np.asarray(z, float))
    back = np.clip(1 - u ** M.TUNNEL_SHAPE, 0, 1) ** (1 / M.TUNNEL_SHAPE)
    hump, ahead = step(z + 262, 112), step(z - 320, 200)
    z0, z1, at, half, extra = M.TUNNEL_BULGE
    bulge = extra * step(z - z0, 50) * step(z1 - z, 50) * step(half - np.abs(u - at), half)
    return back + hump * (mid_side(u) + ahead * (front_side(u) - mid_side(u)) - back) + bulge


def tunnel_y(x, z, base):
    """Underside of the tunnel; `base` where it has no height left."""
    return base + (crest(z) - base) * tunnel_share(x / foot(z), z)


def front(x, z):
    """Underside of the front floor, |x| from the tunnel to the sill."""
    x = np.abs(x)
    y = floor_y(z)
    a, b, half, high = M.RAIL_BEAD
    y = y + high * step(in_capsule(x, z, ((rail_in(a) + rail_out(a)) / 2, a), ((rail_in(b) + rail_out(b)) / 2, b), half), 9) * step(np.minimum(z - a, b - z) + half, 44)
    x0, x1, z0, z1, deep = M.OUTER_DISH
    y = y - deep * step(in_rect(x, z, x0, x1, z0, z1, 14), 9)
    x0, x1, z0, z1, high = M.SEAT_HUMP
    y = y + np.maximum(high * step(in_rect(x, z, x0, x1, z0, z1, 26), 26), edge_rise(x) * step(M.FLOOR_TO - 60 - z, 240))
    return y + 24 * step(x - (M.FLOOR_SIDE - 6), 6)                 # level again where the toe panel begins


def seat(x, z):
    """Underside of the floor under and behind the rear seat, with the step at its front."""
    x = np.abs(x)
    y = seat_y(z)
    x0, x1, z0, z1, high = M.ARM_POCKET                                           # raised over the upper arm's front bolt
    y = np.maximum(y, y + (high - y) * step(in_rect(x, z, x0, x1, z0, z1, 24), 24))
    rail = step(x - 356, 16)
    y = np.maximum(y, y + (rear_floor(z) - y) * rail)
    y = y - 7 * step(in_rect(x, z, 536, 562, -876, -756, 12), 8)                    # [w] bead towards the wheel arch
    low = floor_y(np.maximum(z, M.FLOOR_FROM))
    y = low + (y - low) * step(M.STEP_Z[0] - z, M.STEP_Z[0] - M.STEP_Z[1])
    return np.maximum(y, tunnel_y(x, z, y))


def boot(x, z):
    """Underside of the boot floor."""
    side = np.abs(x)
    y = M.AXLE_FLOOR + (M.BOOT_FLOOR_Y - M.AXLE_FLOOR) * step(-1400 - z, -1400 - M.BOOT_FROM)
    at = M.SHOCK_TOP["at"]
    y = y + M.SHOCK_TOP["raise_"] * step(in_rect(side, z, at[0] - 52, at[0] + 44, at[2] - 46, at[2] + 46, 16), 14)
    y = y + 5 * step(in_rect(side, z, 0, 400, -1452, -1437, 7), 7) + 5 * step(in_rect(side, z, 0, 430, -1236, -1221, 7), 7)       # [w] two ridges across
    wide = .5 * (M.PLATFORM_Y - M.BOOT_FLOOR_Y)
    y = y + (M.PLATFORM_Y - y) * step(side - (wall_x(z) - wide), wide) * step(-1405 - z, 40)
    return y + 22 * step(M.TAIL + 7 - z, 7)


def under(x, z):
    """The floor's underside anywhere between the pedals and the axle, without dishes."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    flat = np.where(z > M.FLOOR_FROM, front(x, np.maximum(z, M.FLOOR_FROM)), seat(x, np.clip(z, M.SEAT_FLOOR_TO, M.FLOOR_FROM)))
    return np.where(np.abs(x) < foot(z), tunnel_y(x, z, flat), flat)


def roof(x, z):
    """The same as far as the tail."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    return np.where(z > M.SEAT_FLOOR_TO, under(x, z), boot(x, z))


def dished(sheet, height, places):
    """Presses round dishes with a hole in their bottom into a panel, for the drains."""
    for x, z, r, deep in places:
        at = lambda a, b: float(height(np.array(x + a), np.array(z + b)))
        y, n = at(0, 0), np.array([at(-9, 0) - at(9, 0), 18, at(0, -9) - at(0, 9)])
        t = M.SHEET
        if deep:
            sheet = cut(sheet, rod((x, y - 40, z), (x, y + 40, z), r + 15, 32))
            lower = [(r, -deep), (r + 6, -deep), (r + 10.5, -1.6), (r + 14, -.1), (r + 17.5, .05)]
            profile = lower + [(a, b + t - .1) for a, b in lower[::-1]]
            sheet = join(sheet, turned(profile, (x, y, z), n, 32))
        else:
            sheet = cut(sheet, rod((x, y - 40, z), (x, y + 40, z), r, 32))
    return sheet


# --- panels ---------------------------------------------------------------------------------------------------------------
def drill(places, y0=100, y1=700):
    return [rod((x, y0, z), (x, y1, z), r, 28) for x, z, r in places]


def pan():
    """Front floor, driver's side: from the tunnel's foot to the sill. The grid follows the rail, so that its bead comes out clean."""
    a, b, half, _ = M.RAIL_BEAD
    u = np.unique(np.concatenate([np.linspace(0, 1, 12), np.linspace(1, 2, 21), np.linspace(2, 2.96, 42), np.linspace(2.96, 3, 5)]))
    z = np.unique(np.concatenate([np.linspace(M.FLOOR_FROM, M.FLOOR_TO, 236), [M.FLOOR_FROM + 3]]))

    def across(U, Z):
        mid = np.interp(Z, [a, b], [(rail_in(a) + rail_out(a)) / 2, (rail_in(b) + rail_out(b)) / 2])
        lines = np.stack([foot(Z) + 1, mid - half - 3, mid + half + 3, np.full_like(Z, M.FLOOR_SIDE)])
        k = np.clip(U.astype(int), 0, 2)
        low, high = np.take_along_axis(lines, k[None], 0)[0], np.take_along_axis(lines, k[None] + 1, 0)[0]
        return low + (high - low) * (U - k), Z
    sheet = dished(field(u, z, front, M.SHEET, across), front, M.DRAINS + M.HOLES)
    lip = field(spread((float(foot(M.FLOOR_TO)) + 2, M.FLOOR_SIDE - 4, 12)), np.array([M.FLOOR_TO - 3, M.FLOOR_TO, M.FLOOR_TO + 2, M.FLOOR_TO + 12]),
                lambda X, Z: floor_y(M.FLOOR_TO) + (Z - M.FLOOR_TO) * .5 - 1.5 * step(Z - M.FLOOR_TO, 2), M.SHEET)                 # under the edge of the toe panel
    return join(sheet, lip)


def tunnel_rows(z, grow=0.0, flange=11.0):
    """Sections of the tunnel: from the flange on the passenger's side over the crest to the other flange."""
    t = np.linspace(0, np.pi / 2, 22)
    u = np.sin(t) ** (2 / M.TUNNEL_SHAPE) * .9985
    rows = []
    for at in z:
        b, w = float(floor_y(at)) + M.SHEET + .05, float(foot(at))
        half = np.stack([u * w, b + (float(crest(at)) - b) * tunnel_share(u, at)], 1)
        out = np.gradient(half, axis=0)
        out = np.stack([-out[:, 1], out[:, 0]], 1)
        half = half + grow * out / np.linalg.norm(out, axis=1, keepdims=True)
        if flange:                                                                  # the same number of points everywhere, then the foot
            half = half[half[:, 1] > b + 8]
            far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(half, axis=0), axis=1))])
            even = np.linspace(0, far[-1], 21)
            half = np.vstack([np.stack([np.interp(even, far, half[:, k]) for k in (0, 1)], 1), [(w + 1, b + 2.4), (w + 5, b), (w + flange, b)]])
        full = np.vstack([(half[1:] * [-1, 1])[::-1], half])
        rows.append(np.column_stack([full, np.full(len(full), at)]))
    return np.array(rows)


def tunnel_solid(z0, z1, grow=0.0):
    """The room under the tunnel as a solid, for cutting."""
    u = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 49))
    u = np.sign(u) * np.abs(u) ** (2 / M.TUNNEL_SHAPE)
    rings = []
    for at in spread((z0, z1, 25)):
        b, w = float(floor_y(at)), float(foot(at)) + grow
        rings.append(np.vstack([np.column_stack([u * w, b + (float(crest(at)) + grow - b) * tunnel_share(u, at), np.full(len(u), at)]), [(w, 60, at), (-w, 60, at)]]))
    return loft(rings)


def tunnel(z0, z1):
    z = np.unique(np.concatenate([[z0, z1], np.arange(-690, 1000, 30), np.arange(-280, -90, 10), np.arange(450, 620, 10)]))
    return lighter(skin(tunnel_rows(z[(z >= z0) & (z <= z1)]), M.SHEET))


def cable_exits():
    """Slots through which the handbrake cable leaves the tunnel, as tools for cutting."""
    a, b, r = M.CABLE_EXIT
    out = rod(a, b, r, 20)
    return out, mirrored(out)


def gearbox_tunnel():
    x0, x1, z0, z1, r = M.LEVER_OPENING
    hole = slab(rect(x0, x1, -z1, -z0, r, 6), 300, (0, 300, 0), UPRIGHT)
    ribs = []
    for at in (-60, 130, 505, 640):                                                # [w] ridges across the hump
        rows = np.concatenate([tunnel_rows([at + d], .8 + lift, 0) for d, lift in ((-9, 0), (-6, 2.2), (-3, 3.6), (0, 4), (3, 3.6), (6, 2.2), (9, 0))])
        ribs.append(lighter(skin(rows[:, 7:-7], .8)))
    xa, xb, za, zb = M.HANDBRAKE_OPENING
    hand = box((xa, xb), (330, 460), (za, zb), 8)
    return join(cut(tunnel(M.FLOOR_FROM, M.FLOOR_TO), hole, hand, *cable_exits()), *[cut(r, hole, hand) for r in ribs])


def lever_cover():
    x0, x1, z0, z1, r = M.LEVER_COVER
    x, z, hole = M.LEVER_HOLE
    lift = M.SHEET + .25

    def height(X, Z):
        y = tunnel_y(X, Z, floor_y(Z)) + lift + 2.5 * step(in_circle(X, Z, (x, z), hole + 14), 8)
        return y + 1.5 * step(in_rect(X, Z, x0 + 22, x1 - 22, z0 + 22, z1 - 22, 24), 7)
    plate = field(spread((x0, x1, 5)), spread((z0, z1, 5)), height, 1.2)
    keep = slab(rect(x0, x1, -z1, -z0, r, 5), 400, (0, 250, 0), UPRIGHT)
    plate = cut(plate ^ keep, rod((x, 300, z), (x, 600, z), hole, 36))
    screws = [rod((a, float(height(np.array(a), np.array(b))) + .8, b), (a, float(height(np.array(a), np.array(b))) + 4, b), 5, 10)
              for a in (x0 + 12, x1 - 12) for b in (z0 + 34, (z0 + z1) / 2, z1 - 34)]
    return join(plate, *screws)


def seat_floor():
    x = np.unique(np.concatenate([spread((0, 250, 9)), spread((250, 440, 6)), spread((440, M.FLOOR_SIDE, 8))]))
    x = np.concatenate([-x[:0:-1], x])
    z = spread((M.SEAT_FLOOR_TO, -720, 7), (-720, M.FLOOR_FROM + 12, 3))
    sheet = field(x, z, lambda X, Z: seat(X, Z) + (Z > M.FLOOR_FROM) * 1.1, M.SHEET)
    arches = [rod((s * 573, M.HUB_Y, -M.AXLE), (s * 900, M.HUB_Y, -M.AXLE), 398, 90) for s in (1, -1)]
    return dished(cut(sheet, *arches, *cable_exits()), seat, [(s * a, b, r, deep) for a, b, r, deep in M.SEAT_HOLES for s in (1, -1)])


def torn(shape):
    """The hole that rust has torn into this car's floor, passenger's side."""
    outline = np.array(M.TORN_HOLE, float) * [1, -1]
    return cut(shape, slab(outline, 90, (0, 205, 0), UPRIGHT))


def boot_floor():
    """Middle part of the boot floor and its two raised sides. The grid follows the walls between them."""
    u = np.unique(np.concatenate([np.linspace(0, .94, 44), np.linspace(.94, 1.03, 11), np.linspace(1.03, 2, 26)]))
    u = np.concatenate([-u[:0:-1], u])
    z = spread((M.TAIL, M.TAIL + 12, 2.5), (M.TAIL + 12, -1490, 12), (-1490, -1190, 6), (-1190, M.SEAT_FLOOR_TO + 10, 10))

    def across(U, Z):
        w, side = wall_x(Z), np.abs(U)
        return np.sign(U) * np.where(side < 1, side * (w - 6), w - 6 + (side - 1) * (810 - w)), Z
    whole = field(u, z, lambda X, Z: boot(X, Z) + (Z > M.SEAT_FLOOR_TO) * 1.1, M.SHEET, across)
    arches = [rod((s * 573, M.HUB_Y, -M.AXLE), (s * 900, M.HUB_Y, -M.AXLE), 398, 90) for s in (1, -1)]
    at = M.WELL["at"]
    holes = [rod((at[0], 300, at[1]), (at[0], 700, at[1]), M.WELL["top"] + 1, 96)]
    holes += drill([(a, b, r) for a, b, r in M.BOOT_HOLES] + [(s * a, b, r) for a, b, r in M.PLATFORM_HOLES for s in (1, -1)] + [M.FILLER_HOLE, M.SENDER_HOLE] + [(s * (sum(M.REAR_ARM["x"]) / 2 + 3), b, 5.5) for b in M.REAR_ARM_BOLTS for s in (1, -1)])
    zs = np.linspace(M.TAIL - 5, -1300, 40)
    edge = np.stack([platform_out(zs), -zs], 1)
    out = [slab(np.vstack([edge, [(1000, 1300), (1000, -M.TAIL + 5)]]), 600, (0, 200, 0), UPRIGHT)]
    out.append(mirrored(out[0]))
    whole = cut(whole, *arches, *out, *holes)
    ribs = []
    for x, z0, z1 in M.TANK_RIBS:                                                 # ridges over the tank, pressed upwards
        ribs.append(ridge((x, z0), (x, z1), 13, 6, lambda a, b: np.full(np.shape(a), M.BOOT_FLOOR_Y)))
    whole = pressed(whole, ribs)
    line_ = np.stack([wall_x(zs) + 3, -zs], 1)
    left = slab(np.vstack([line_, [(900, 1300), (900, -M.TAIL + 5)]]), 600, (0, 200, 0), UPRIGHT)
    left = left - box((0, 1000), (100, 900), (-1420, -1000))
    right = mirrored(left)
    return cut(whole, left, right), whole ^ left, whole ^ right


def side_extension():
    """Closes the gap between the raised side of the boot floor and the rear fender: a narrow pocket behind the wheel, with a drain."""
    lower_x, lower_y = line([(z, x) for z, x, _ in M.SIDE_EXTENSION]), line([(z, y) for z, _, y in M.SIDE_EXTENSION])
    z0, z1 = M.SIDE_EXTENSION[0][0], M.SIDE_EXTENSION[-1][0]
    high = M.PLATFORM_Y - M.SHEET - .4

    def wall(z, s):
        """From the raised side (s 0) down to the fender's lower edge (s 1)."""
        top, xb, yb = float(platform_out(z)) - 2, float(lower_x(z)), float(lower_y(z))
        return np.array([top + (xb - top) * s - M.SIDE_EXTENSION_BULGE * np.sin(np.pi * s), high + (yb - high) * s, z])
    rows = [[(wall(z, 0)[0] - 12, high, z), *[wall(z, s) for s in np.linspace(0, 1, 9)], wall(z, 1) + [4, 2.0, 0]] for z in spread((z0, z1, 22))]
    sheet = lighter(skin(np.array(rows), M.SHEET))
    ends = [slab([tuple(wall(z, s)[:2]) for s in np.linspace(1, 0, 7)] + side, M.SHEET, (0, 0, z - M.SHEET / 2), np.eye(3)) for z, side in zip((z0, z1), M.SIDE_EXTENSION_ENDS)]
    z, r = M.SIDE_EXTENSION_DRAIN
    p, way = wall(z, .84), unit(np.cross(wall(z, .8) - wall(z, .9), (0, 0, 1.0)))
    way = way if way[0] > 0 else -way                                               # outwards, into the pocket
    plug = turned([(0, -2.2), (r + .5, -2.2), (r - .5, 0), (r - .5, 1.2), (r + 3.5, 1.2), (r + 2.5, 3), (0, 3)], p, way, 16)
    return cut(join(sheet, *ends), rod(p - way * 12, p + way * 12, r, 20)), plug


def filler_collar():
    """The tube on the raised side of the boot floor through which the fuel filler comes up."""
    c, (x, z, _) = M.FILLER_COLLAR, M.FILLER_HOLE
    p, way, r = np.array([x, M.PLATFORM_Y + M.SHEET + .3, z]), unit(c["way"]), c["r"]
    end = p + way * c["long"]
    tube = join(rod(p - way * 60, end, r, 40), rod(end - way * 14, end - way * 6, r + 3, 40))
    flange = rod(p, p + np.array([0, M.SHEET, 0]), c["flange"], 40)
    return cut(join(tube, flange), rod(p - way * 90, end + way * 9, r - 1.2, 40), box((x - 200, x + 200), (p[1] - 200, p[1]), (z - 200, z + 200)))


def ridge(a, b, half, high, base):
    """A long pressed ridge as two bodies: the hollow under it, and the same grown by the thickness of the sheet."""
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([way[1], -way[0]])
    out = []
    for grow in (0, M.SHEET):
        rings = []
        long = np.linalg.norm(b - a)
        for s in np.concatenate([np.linspace(-1, 0, 6) * half, np.linspace(0, long, 9)[1:-1], long + np.linspace(0, 1, 6) * half]):
            past = max(-s, s - long, 0) / half                                       # beyond the ends it closes like the end of a capsule
            k = np.sqrt(max(0, 1 - past ** 2))
            w, h = max(half * k, .8) + grow, max(high * k, .05) + grow
            t = np.linspace(0, np.pi, 11)
            at = a + way * s
            x, z = at[0] + side[0] * np.cos(t) * w, at[1] + side[1] * np.cos(t) * w
            y = base(x, z)
            top = np.stack([x, y + h * np.sin(t) ** .8, z], 1)
            low = np.stack([x[[-1, 0]], y[[-1, 0]] - (.1 if grow else 4), z[[-1, 0]]], 1)
            rings.append(np.vstack([top, low]))
        out.append(loft(rings))
    return out


def pressed(sheet, ridges):
    """Presses ridges upwards into a sheet."""
    return join(cut(sheet, *[low for low, _ in ridges]), *[high - low for low, high in ridges])


def well_y(x, z):
    return M.WELL["y"] + M.WELL["slope"] * (z - M.WELL["at"][1]) + 0 * x


def spare_well():
    (cx, cz), r, top, c = M.WELL["at"], M.WELL["r"], M.WELL["top"], M.WELL["corner"]
    high = M.BOOT_FLOOR_Y + M.SHEET + .1
    a = np.linspace(0, 2 * np.pi, 97)[:-1]

    def rings(grow):
        out = []
        for radius in np.concatenate([[1.5], np.linspace(16, r - c, 22)]):
            x, z = cx + radius * np.cos(a), cz + radius * np.sin(a)
            out.append(np.stack([x, well_y(x, z) + grow, z], 1))
        for t in np.linspace(0, np.pi / 2, 7)[1:]:
            radius = r - c + c * np.sin(t) - grow * np.sin(t)
            x, z = cx + radius * np.cos(a), cz + radius * np.sin(a)
            out.append(np.stack([x, well_y(x, z) + c * (1 - np.cos(t)) + grow * np.cos(t), z], 1))
        for s in (.5, 1):
            radius = r + (top - r) * s - grow
            x, z = cx + radius * np.cos(a), cz + radius * np.sin(a)
            low = well_y(x, z) + c
            out.append(np.stack([x, low + (high + (3 if grow else 0) - low) * s, z], 1))
        return out
    body = loft([q[::-1] for q in rings(0)]) - loft([q[::-1] for q in rings(M.SHEET)])
    lip = turned([(top - .9, 0), (top + 13, 0), (top + 13, M.SHEET), (top - .9, M.SHEET)], (cx, high, cz), UP, 96)
    a, b, half, high = M.WELL_RIB
    body = pressed(lighter(join(body, lip)), [ridge(a, b, half, high, well_y)])
    return dished(body, well_y, [(x, z, r, 6) for x, z, r in M.WELL_DRAINS])


# --- plugs ------------------------------------------------------------------------------------------------------------------
def plug(x, z, r, y, deep=0):
    """A rubber plug pressed into a hole from above; y is the underside of the sheet around the dish."""
    y -= deep
    top = M.SHEET + .1
    profile = [(0, -2.6), (r + .6, -2.6), (r - .6, 0), (r - .6, top), (r + M.PLUG_LIP, top), (r + M.PLUG_LIP - 1, top + 2.6), (r - 5, top + 2.8), (r - 7, top + .6), (0, top + .6)]
    return turned(profile, (x, y, z), UP, 18)


def plugs(side):
    out = [plug(side * x, z, r, float(front(np.array(x), np.array(z))), deep) for x, z, r, deep in M.DRAINS + M.HOLES]
    return join(*out, *[plug(side * x, z, r, float(seat(np.array(x), np.array(z))), deep) for x, z, r, deep in M.SEAT_HOLES])


def boot_plugs():
    out = [plug(x, z, r, float(boot(np.array(x), np.array(z)))) for x, z, r in M.BOOT_HOLES]
    out += [plug(s * x, z, r, float(boot(np.array(s * x), np.array(z)))) for x, z, r in M.PLATFORM_HOLES for s in (1, -1)]
    return join(*out, *[plug(x, z, r, float(well_y(np.array(x), np.array(z))), 6) for x, z, r in M.WELL_DRAINS])


# --- on the floor -------------------------------------------------------------------------------------------------------------
def crossmember(size, low=16.0):
    """A hat across the car: over the flat floor `high`, over the tunnel lower, its ends turned up along the sills."""
    z0, z1 = size["z"]
    f, out, mid = size["flange"], size["out"], (z0 + z1) / 2
    half = tunnel_rows([mid], 0, 0)[0][:, :2]
    half = half[half[:, 0] >= 0]
    half = half[half[:, 1] > floor_y(mid) + 12]
    x = np.concatenate([half[:, 0], np.linspace(half[-1, 0] + 7, out - 44, 18), [out - 26, out - 9, out]])
    w = float(foot(mid))

    def level(a, z):
        """Just above the floor or the tunnel, which lie double where the tunnel is welded on and thicker upwards on its flanks."""
        a = min(a, 640.0)
        at = lambda b: float(under(np.array(b), np.array(z)))
        double = M.SHEET if w - 3 < a < w + 15 else 0
        return at(a) + (M.SHEET + .3) * np.hypot(1, (at(a + 2) - at(max(a - 2, 0))) / (4 if a >= 2 else a + 2)) + double

    def base(z):
        y = np.array([level(a, z) for a in x])
        y[-2:] = [y[-3] + 34, float(floor_y(mid)) + size["end"]]
        return y
    middle = np.stack([x, base(mid)], 1)
    t = np.gradient(middle, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.linalg.norm(t, axis=1, keepdims=True)
    high = low + (float(floor_y(mid)) + size["high"] - (float(floor_y(mid)) + 1) - low) * step(x - w * .96, 56)
    high[-3:] = [size["high"] * .8, 34, 26]
    top = middle + n * high[:, None]
    top[0, 0] = 0
    rows = []
    for k in range(len(x)):
        a, line_ = top[k], []
        for z, s in ((z0, 1), (z1, -1)):
            b = np.array([x[k], level(x[k], z) if k < len(x) - 2 else middle[k, 1]])
            side = [(*b, z - s * f), (*b, z - s * 2), (*(b * .9 + a * .1), z + s * 1), (*(b * .08 + a * .92), z + s * 7), (*a, z + s * 12)]
            line_ += side if s > 0 else side[::-1]
        rows.append(line_)
    rows = np.array(rows)
    full = np.concatenate([(rows[1:] * [-1, 1, 1])[::-1], rows])
    shape = cut(lighter(skin(full[:, ::-1], 1.3)), *cable_exits())
    slots = [slab(slot((s * a - 14, -mid), (s * a + 14, -mid), 10.5, 6), 60, (0, float(floor_y(mid)) + size["high"] - 24, 0), UPRIGHT) for a in M.CROSS_HOLES for s in (1, -1)]
    room = [rod((s * x, 190, z), (s * x, float(floor_y(z)) + 16, z), r + M.PLUG_LIP + 3, 24) for x, z, r, _ in M.HOLES for s in (1, -1)]                # round the floor's plugs
    return cut(shape, *slots, *room)


def seat_plate():
    """Small pressed pyramid that the front seat's inner rail is screwed to."""
    x, z, half, high = M.SEAT_PLATE
    y = float(floor_y(z)) + M.SHEET + .1

    def rings(t):
        out = [(half + 9, 0), (half + 9, 1.4), (half - 4, 1.5), (half * .5, high - 3), (half * .5 - 4, high)] if not t else [(half - 6, -1), (half - 6, 1.4), (half * .5 - 2, high - 4), (half * .5 - 6, high - 1.5)]
        return [np.array([(x + a, y + b, z - .75 * a), (x + a, y + b, z + .75 * a), (x - a, y + b, z + .75 * a), (x - a, y + b, z - .75 * a)])[::-1] for a, b in out]
    return cut(loft(rings(0)), loft(rings(1)), rod((x, y + high - 9, z), (x, y + high + 9, z), 5.5, 16), rod((x - 80, y + high * .5, z), (x + 80, y + high * .5, z), 8, 16))


def cable_guide(side):
    """The eye that leads the handbrake cable past the tunnel."""
    x, y, z = M.CABLE_GUIDE[side]
    s = 1 if side == "left" else -1
    roof = float(seat(np.array(x), np.array(z)))
    eye = turned([(6.2, -6), (8.6, -6), (8.6, 6), (6.2, 6)], (s * x, y - 1.5, z), (0, 0, 1), 20)
    strap = slab([(7, -4), (30, roof - y - 2.2), (46, roof - y - 2.2), (46, roof - y - .2), (28, roof - y - .2), (5, -2)], 22, (0, 0, 0), np.eye(3), middle=True)
    strap = strap if s > 0 else mirrored(strap)
    return join(eye, strap.translate((s * x, y, z)))


def mount_bracket():
    """Angle inside the tunnel to which the gearbox crossmember is bolted."""
    x0, y, (z0, z1) = M.MOUNT_BRACKET["x"], M.MOUNT_BRACKET["y"], M.MOUNT_BRACKET["z"]
    z = spread((z0, z1, 12))
    rows = []
    for at in z:
        u = np.linspace(1, 0, 200)
        side = floor_y(at) + (crest(at) - floor_y(at)) * tunnel_share(u, at)
        w = lambda h, at=at, side=side: float(np.interp(h, side, u * foot(at))) - 5
        rows.append([(x0, y + 26, at), (x0, y + 6, at), (x0 + 4, y + .6, at), (w(y + 8) - 8, y + .6, at), (w(y + 12), y + 5, at), (w(y + 40), y + 40, at), (w(y + 62), y + 62, at)])
    shape = skin(np.array(rows), 1.8)
    return cut(shape, *[rod((x, y - 10, a), (x, y + 40, a), 10.5, 18) for x, a in M.MOUNT_BRACKET["bolts"]])


def hanger_plate():
    """Angle against the tunnel's foot through which the exhaust's hanger is bolted; it lies inside the rear crossmember."""
    p, rows = M.HANGER_PLATE, []
    for at in np.linspace(*p["z"], 5):
        u, y = np.linspace(1, 0, 200), float(floor_y(at))
        side = lambda h, at=at, u=u, y=y: float(np.interp(y + h, y + (crest(at) - y) * tunnel_share(u, at), u * foot(at)))
        rows.append([(side(h) + 2.3, y + h, at) for h in np.linspace(p["high"], 16, 5)] + [(float(foot(at)) + 13, y + 2.4, at), (float(foot(at)) + 22, y + 1.4, at), (p["x"], y + 1.4, at)])
    shape = skin(np.array(rows), 1.8)
    y = float(floor_y(p["bolts"][0][1])) + 3
    nuts = [cut(turned([(3.6, 0), (7.5, 0), (7.5, 7), (3.6, 7)], (x, y, z), UP, 6)) for x, z in p["bolts"]]
    return join(cut(shape, *[rod((x, y - 9, z), (x, y + 9, z), 4.4, 14) for x, z in p["bolts"]]), *nuts)


def studs():
    """Two bolts that come through the passenger's floor on this car."""
    out = []
    for x, z in M.BELT_STUDS:
        y = float(under(x, z))
        out.append(rod((x, M.BELT_STUD_Y, z), (x, y + 6, z), 5, 14))
        out.append(rod((x, y - 5, z), (x, y - .1, z), 9.5, 6))
        out.append(rod((x, y + M.SHEET + .1, z), (x, y + 8, z), 9, 6))
    return join(*out)


def parts():
    left = pan()
    right = mirrored(left)
    middle, side_left, side_right = boot_floor()
    yield from pair("floor-front", "Front floor pan", "Panel de piso delantero", left, STEEL, "scan",
                    "Height from four drains seen in three photos each and from the mats inside; its climb to the sill from the outline against the light in three photos; beads and holes from the pressing sold for the Cortina, laid over those drains", (.12, -.55, 0), 6,
                    ([(21, "1")], [(21, "1")]), "floor", right)
    yield Part("gearbox-tunnel", "Tunnel with the opening for the gear lever", "Túnel de caja de cambios y cardan", gearbox_tunnel(), STEEL, "drawing",
               "Crest at the rear seat from two photos, foot and hump from the pressing; the opening is estimated", (0, .42, 0), 5, [(21, "1")], "floor")
    yield Part("gear-lever-cover", "Cover over the gear lever's opening", "Tapa de abertura palanca de cambios", lever_cover(), STEEL, "estimated",
               "Hidden under the console; the lever comes through where the photos show it", (0, .62, 0), 2, [(21, "28")], "gear-lever-cover")
    yield Part("floor-rear-seat", "Floor under the rear seat", "Piso bajo asiento trasero", torn(seat_floor()), STEEL, "scan",
               "Step and slope from the hole and three scratches seen in four photos, within 5 mm; how it rises behind the seat is estimated. The hole in it is this car's rust", (0, -.55, -.10), 6, [(21, "1")], "floor")
    yield Part("floor-boot", "Boot floor", "Piso de baúl", middle, STEEL, "drawing", "Form and ribs from the pressing sold for the Cortina; its height is estimated from the fuel tank below it", (0, -.42, -.35), 6, [(21, "2")], "floor")
    extension, drain_plug = side_extension()
    yield Part("floor-boot-left", "Raised side of the boot floor with its side extension, left", "Lateral y extensión de piso de baúl izquierdos", join(side_left, extension), STEEL, "drawing",
               "Raised side from the pressing sold for the Cortina; the extension bridges the gap to the fender's lower edge, form after the catalogue's drawing. Not seen in any photo", (.30, -.42, -.35), 6, [(21, "2"), (21, "13")], "floor")
    yield Part("floor-boot-right", "Raised side of the boot floor with its side extension and the fuel filler's tube, right", "Lateral y extensión de piso de baúl derechos, con tubo de llenado", join(side_right, mirrored(extension), filler_collar()), STEEL, "drawing",
               "Raised side from the pressing sold for the Cortina; tube and extension after the catalogue's drawing, the tube round the neck of the tank. Not seen in any photo", (-.30, -.42, -.35), 6, [(21, "2"), (21, "13"), (21, "18")], "floor")
    yield Part("spare-wheel-well", "Well of the spare wheel", "Alojamiento de rueda de auxilio", spare_well(), STEEL, "scan", "Outline in four photos within 6 pixels, its three drains triangulated", (0, -.62, -.35), 5, [(21, "2")], "floor")
    yield Part("floor-plugs", "Rubber plugs of the floor", "Tapones de goma de piso", join(plugs(1), plugs(-1)), RUBBER, "catalogue", "1.50 in and 1.25 in holes, catalogue p. 23; where they sit from the photos and the pressing", (0, .22, 0), 1, [(21, "21"), (21, "22")], "floor")
    yield Part("floor-plugs-boot", "Rubber plugs of the boot floor, the wheel well and the side extensions", "Tapones de goma de piso de baúl", join(boot_plugs(), drain_plug, mirrored(drain_plug)), RUBBER, "catalogue",
               "1.50 in and 1.25 in holes, catalogue p. 23; the well's three from the photos; those of the side extensions estimated", (0, .22, -.35), 1, [(21, "21"), (21, "22"), (21, "25")], "floor")
    yield Part("floor-crossmember-front", "Crossmember under the front seats", "Travesaño de piso delantero", crossmember(M.CROSS_FRONT), STEEL, "drawing", "Form from the catalogue's drawing, place from the pressing", (0, .30, 0), 4, [(21, "9")], "floor-crossmember")
    yield Part("floor-crossmember-rear", "Crossmember in front of the rear seat", "Travesaño de piso trasero", crossmember(M.CROSS_REAR), STEEL, "drawing", "Form from the catalogue's drawing; it stands before the step that the photos show from below", (0, .30, -.05), 4, [(21, "10")], "floor-crossmember")
    plate, bracket = seat_plate(), mount_bracket()
    yield Part("seat-rail-plates", "Plates under the front seats' rails", "Placas de sujeción de corredera de asiento", join(plate, mirrored(plate)), STEEL, "drawing", "Hidden under the carpet; form from the catalogue's drawing", (0, .26, 0), 3, [(21, "7"), (21, "8")])
    yield Part("handbrake-cable-guides", "Guides of the handbrake cable", "Soportes guía de cable de freno de mano", join(cable_guide("left"), cable_guide("right")), STEEL, "scan", "Where the cable passes in five photos", (0, -.66, 0), 4, [(21, "5"), (21, "6")])
    yield Part("gearbox-mount-brackets", "Brackets for the gearbox crossmember", "Refuerzos de montaje trasero de motor", join(bracket, mirrored(bracket)), STEEL, "drawing", "Meet the ends of the gearbox crossmember; form from the catalogue's drawing", (0, -.62, 0), 4, [(21, "3"), (21, "4")])
    yield Part("exhaust-hanger-plate", "Reinforcement of the floor at the exhaust's hanger", "Refuerzo panel de piso, soporte de escape", hanger_plate(), STEEL, "drawing", "Hidden inside the rear crossmember; where the hanger is bolted through the floor, form after the catalogue's drawing", (.10, .44, -.05), 3, [(172, "13")])
    yield Part("floor-bolts-right", "Bolts through the passenger's floor", "Bulones pasantes en piso del acompañante", studs(), "zinc plated steel", "scan", "Triangulated in five photos; most likely the anchors of a seat belt buckle", (-.12, -.72, 0), 3, [], "floor-bolts")
