"""Between engine bay and cabin: toe panel with the tunnel's arch, the shelves for heater and brake servo, water channel under the windscreen,
the beam that carries the dashboard, and the panels beside the footwells."""
import numpy as np

import floor as F
import measurements as M
from part import Part, pair
from sheet import UPRIGHT, cut, in_rect, join, lighter, line, loft, mirrored, rect, rod, rounded, skin, slab, spread, step, turned

STEEL, RUBBER = "painted steel", "rubber"
THIN = .8                                     # the heater's box and duct leave no more room than this
toe_z = line([(y, z) for y, z in M.TOE])
wall_z = line([(x, z) for x, z in M.REAR_WALL])
UP = (0, 1, 0)


def ledge(x):
    """Height of the shelf: low under the heater, high on the driver's side."""
    return np.interp(np.asarray(x, float), *zip(*M.LEDGE))


def toe(x, y):
    """z of the toe panel's cabin side."""
    a, b, back = M.TOE_ARCH
    return toe_z(y) - THIN - back * step(np.abs(x) - a, b - a) * step(y - 385, 80) * (1 - step(y - 560, 60))


def rear_wall(x, y):
    """z of the wall behind the shelf."""
    side = np.clip((np.asarray(x, float) - 100) / 150, 0, 1)
    lean = M.REAR_WALL_LEAN[0] + (M.REAR_WALL_LEAN[1] - M.REAR_WALL_LEAN[0]) * side
    z = wall_z(np.abs(x)) + lean * (y - ledge(x))
    x0, x1, back = M.WIPER_BOX
    inside = step(in_rect(x, 0 * x, x0, x1, -500, 500, 10), 10)
    return z + (back - z) * inside


def profile(x):
    """The panel's section at x, from the floor up over the shelf to the flange for the hood's seal."""
    top = float(ledge(x))
    a = np.concatenate([np.linspace(M.TOE[0][0], 600, 20), np.linspace(600, top - 9, 4)[1:]])
    rows = [(y, float(toe(x, y))) for y in a]
    z = M.WALL_Z - THIN
    rows += [(top - 3, z - 1), (top, z - 6)]
    back = float(rear_wall(x, top))
    rows += [(top, back + (z - 6 - back) * s) for s in (.75, .5, .25)] + [(top, back + 4), (top + 2, back + 1), (top + 10, float(rear_wall(x, top + 10)))]
    rows += [(y, float(rear_wall(x, y))) for y in np.linspace(top + 10, M.WALL_TOP - 8, 6)[1:]]
    end = float(rear_wall(x, M.WALL_TOP))
    return rows + [(M.WALL_TOP - 2, end + .2), (M.WALL_TOP - .6, end + .5), (M.WALL_TOP, end + 1)]


def bulkhead():
    x0, x1, _ = M.WIPER_BOX
    a, b = M.LEDGE[0][0], M.LEDGE[-1][0]
    x = spread((-689, -460, 14), (-460, x0 - 4, 24), (x0 - 4, x0 + 14, 3), (x0 + 14, a, 12), (a, b, 10), (x1 - 14, x1 + 4, 3), (x1 + 4, 460, 24), (460, 689, 14))
    x = x[(x >= -689) & (x <= 689)]
    rows = np.array([[(at, y, z) for y, z in profile(at)] for at in x])
    sheet = lighter(skin(rows, THIN), .15)
    gap = F.tunnel_solid(700, 1100, M.SHEET - .1)
    under_toe = [(y, z) for y, z in M.TOE] + [(600, 1300), (100, 1300), (100, 775)]
    front = slab([(p[1], p[0]) for p in under_toe], 1400, (-700, 0, 0), np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)).translate((1400, 0, 0))
    arch = cut(F.tunnel(M.FLOOR_TO - 1.5, M.WALL_Z - THIN), front)
    shape = join(cut(sheet, gap), arch)

    h = M.HEATER_HOLES
    cx, cz, r = h["blower"]
    up = [rod((cx, 600, cz), (cx, 660, cz), r, 48)]
    for key in ("air", "left"):
        p, q, z0, z1 = h[key]
        up.append(slab(rect(p, q, -z1, -z0, 10), 60, (0, 600, 0), UPRIGHT))
    through = [rod((x, y, 900), (x, y, 1100), r, 24) for x, y, r in M.WALL_HOLES.values()]
    sx, sy, sr = M.STEERING_HOLE
    at = np.array([sx, sy, float(toe(sx, sy))])
    way = np.array([-.17, -.55, .82])
    through.append(rod(at - way * 90, at + way * 90, sr, 36))
    x0, x1, _ = M.WIPER_BOX
    through.append(slab(rect(x0 + 40, x1 - 62, 800, 840, 8), 160, (0, 0, 730), np.eye(3)))                      # window for the wiper's crank
    ring = turned([(r - 3, 0), (r + 13, 0), (r + 13, 2), (r + 3, 2.2), (r, 9), (r - 1.4, 9), (r - 3, 3)], (cx, M.LEDGE[0][1] - 9.4, cz), UP, 48)     # raised edge of the blower's hole, on the cabin side
    up += [rod((x, 720, z), (x, 800, z), r, 32) for x, z, r in M.SHELF_HOLES]
    shape = cut(shape, *up, *through, rod(*M.TUNNEL_HOLE, 24))
    beads = []
    for x, y0, y1 in ((-560, 420, 575), (-470, 420, 575), (-380, 420, 575), (340, 470, 585), (430, 420, 575), (540, 420, 575)):      # [e] upright beads in the toe panel
        rows = []
        for s in np.linspace(0, 1, 13):
            y = y0 + (y1 - y0) * s
            k = np.sqrt(max(1e-3, 1 - (2 * s - 1) ** 6))
            z = float(toe(x, y)) + THIN
            slope = np.array([float(toe(x, y + 4) - toe(x, y - 4)), -8.0])
            n = np.array([0, slope[0], slope[1]]) / np.hypot(*slope) * -1
            t = np.linspace(0, np.pi, 7)
            rows.append(np.vstack([[(x + 13 * k * np.cos(v), y, z) + n * (4 * k * np.sin(v)) for v in t], [np.array([x - 13 * k, y, z]) - n * .5, np.array([x + 13 * k, y, z]) - n * .5]]))
        beads.append(loft(rows))
    return join(shape, ring, *beads)


front_z, front_y = line(M.COWL_FRONT_Z), line(M.COWL_TOP)


def water_channel():
    """The box that catches the rain under the cowl panel. Its floor falls to a drain at either end."""
    side = M.COWL_SIDE
    x = spread((-side, side, 22))
    rows = []
    for at in x:
        low = M.COWL_FLOOR - 9 * float(step(abs(at) - 380, side - 400))
        zf, yf = float(front_z(abs(at))), float(front_y(abs(at)))
        zr = float(rear_wall(at, low)) - 1.4
        top = float(rear_wall(at, low + 22)) - 1.4
        back = 44 + 14 * float(step(400 - abs(at), 120))                            # leaves room for the demister ducts
        flat = [(low + 22, top), (low, zr), (low, zf + back), (yf - 16, zf + 2), (yf, zf - 3), (yf - 1.5, zf - 17)]
        q = rounded([(b, a) for a, b in flat], [0, 6, 12, 5, 2, 0], 3)
        rows.append([(at, b, a) for a, b in q])
    trough = lighter(skin(np.array(rows), M.SHEET), .15)
    ends = []
    for s in (1, -1):                                                              # closed at both ends
        at = s * side
        low = M.COWL_FLOOR - 9
        zf, yf, zr = float(front_z(side)), float(front_y(side)), float(rear_wall(at, low)) - 1.4
        outline = [(zr, low + .4), (zf + 44, low + .4), (zf + 4, yf - 14), (zf + 20, yf - 12), (662, 881), (692, 870), (752, 861), (float(rear_wall(at, 850)) - 3, 850)]        # under the slotted panel
        ends.append(slab(outline, M.SHEET, (at - s * .5, 0, 0), np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)))
    dx, dz, r = M.COWL_DRAIN
    drains = [rod((s * dx, 780, dz), (s * dx, 815, dz), r, 24) for s in (1, -1)]
    return cut(join(trough, *ends), *drains)


def cowl_drain():
    """Spout under the drain that leads the water out behind the front fender."""
    dx, dz, r = M.COWL_DRAIN
    y = M.COWL_FLOOR - 9
    collar = turned([(r - 2.2, 3), (r + 7, 3), (r + 7, 1.2), (r - .4, 1.2), (r - .4, -14), (r - 2.2, -14)], (dx, y, dz), UP, 28)
    path = rounded([(dx, y - 10, dz), (dx, y - 26, dz), (dx + 40, y - 34, dz)], [0, 16, 0], 6)
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)

    def pipe(radius, grow=0):
        t = np.gradient(path, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out = []
        for i, (p, w) in enumerate(zip(path, t)):
            u = np.cross(w, (0, 0, 1.0))
            u /= np.linalg.norm(u)
            p = p + w * (grow * (-1 if i == 0 else 1 if i == len(path) - 1 else 0))
            out.append(p + radius * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(w, u)))
        return loft(out)
    return join(collar, pipe(r) - pipe(r - 2.2, 2))


def dash_beam():
    """Channel across the car under the front of the water channel."""
    (y0, y1), (z0, z1), out = M.DASH_BEAM["y"], M.DASH_BEAM["z"], M.DASH_BEAM["out"]
    flat = rounded([(z0 - 12, y1), (z0, y1), (z0 + 3, y0), (z1 - 3, y0), (z1, y1), (z1 + 12, y1)], [0, 3, 7, 7, 3, 0], 3)
    x = spread((-out + 14, out - 14, 60))
    beam = skin(np.array([[(at, b, a) for a, b in flat] for at in x]), 1.5)
    feet = []
    for s in (1, -1):
        feet.append(slab(rect(z0 - 22, z1 + 22, y0 - 26, y1 + 6, 8), 2, (s * (out - 13), 0, 0), np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)))
    slots = [slab(rect(at - 26, at + 26, -(z0 + z1) / 2 - 9, -(z0 + z1) / 2 + 9, 8.5, 4), 30, (0, y0 - 10, 0), UPRIGHT) for at in (-520, -340, -160, 40, 520)]
    bolts = [rod((at, y0 - 10, (z0 + z1) / 2), (at, y0 + 20, (z0 + z1) / 2), 5.5, 14) for at in (234.5, 346.5)]      # for the steering column
    return cut(join(beam, *feet), *slots, *bolts)


pillar_x = line([(y, x) for y, x in M.PILLAR_X])


def hinge_pillar():
    """Panel beside the footwell, from the sill to the cowl, with its slanting beads."""
    z0, z1 = M.PILLAR_Z
    y = spread((M.SILL_INNER[5][1] + 1.5, 846, 16))
    rows = []
    for at in y:
        front = min(z1 + 60 * float(step(at - 590, 120)), M.AXLE - M.arch(at, 398) if at < 672 else 1e9)
        rows.append([(float(pillar_x(at)), at, z) for z in np.linspace(z0, front, 9)])
    panel = skin(np.array(rows), M.SHEET)
    beads = []
    for a, b in M.PILLAR_BEADS:                                                      # made lying down, x for z and z for y, then stood up
        beads.append([v.transform(np.column_stack([np.array([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]]), np.zeros(3)])) for v in F.ridge(a, b, 15, 8, lambda u, v: pillar_x(v))])
    lip = skin(np.array([[(float(pillar_x(at)) + w, at, z0) for w in (0, 8, 16)] for at in y])[:, ::-1], M.SHEET)
    return join(F.pressed(panel, beads), lip)


def parts():
    yield Part("bulkhead", "Bulkhead between engine bay and cabin", "Panel parallamas (torpedo)", bulkhead(), STEEL, "scan",
               "Wall and both shelves on the scan within 5 mm; the toe panel follows the footwells as far as the mats show it; openings from the catalogue's drawing and from what passes through them", (0, .34, .55), 5,
               [(36, "1"), (39, "1"), (39, "31")])
    yield Part("water-channel", "Water channel under the windscreen", "Canal de desagüe bajo parabrisas", water_channel(), STEEL, "estimated",
               "Hidden under the slotted panel; it meets the measured wall in front and the windscreen's edge behind, and leaves room for the wiper linkage", (0, .62, .30), 4, [(39, "1")], "cowl")
    drain = cowl_drain()
    yield Part("cowl-drains", "Drains of the water channel", "Desagües de torpedo", join(drain, mirrored(drain)), RUBBER, "estimated", "Not seen in any photo", (0, .36, .42), 3, [], "cowl")
    yield Part("dashboard-crossmember", "Crossmember that carries the dashboard", "Travesaño de tablero", dash_beam(), STEEL, "estimated", "Hidden behind the dashboard and not in the catalogue's drawings", (0, .50, -.12), 4)
    yield from pair("hinge-pillar", "Panel beside the footwell", "Pilar exterior, panel lateral de torpedo,", hinge_pillar(), STEEL, "drawing", "Form from the catalogue's drawing, between door frame, sill and wheel arch", (.34, .06, .16), 5,
                    ([(39, "6")], [(39, "5")]))
