"""Tank with its straps, filler and sender, the lines along the car, and the filter."""
import numpy as np

import measurements as M
from part import Part
from shapes import band, bolt, box, flow, frame, hexagon, hull, join, loft, pipe, put, rounded, strap, turned, unit, worm_clamp

STEEL, RUBBER, PLASTIC, ZINC = "painted steel", "rubber", "white plastic", "zinc plated steel"


def rise(z):
    """How much higher the tank's bottom lies towards the rear."""
    a, b = np.array(sorted(M.TANK_RISE), float).T
    return np.interp(z, a, b)


def flange_height(x, z):
    """The flange climbs towards the rear and towards the passenger's side."""
    left, right = (np.interp(z, *np.array(sorted(side), float).T) for side in (M.TANK_FLANGE_LEFT, M.TANK_FLANGE_RIGHT))
    (x0, z0), (x1, z1) = M.TANK_FLANGE[0], M.TANK_FLANGE[3]
    edge = x0 + (x1 - x0) * (z0 - np.asarray(z, float)) / (z0 - z1)
    share = np.clip((edge - np.asarray(x, float)) / (edge - M.TANK_FLANGE[1][0]), 0, 1)
    return left + (right - left) * share


def outline(front, passenger, rear, driver, cut=None, steps=9, sides=8):
    """The flange's outline moved inwards by a distance for each side, with round corners and points along its sides: (x, z). cut: another radius for the front corner on the passenger's side."""
    c = np.array(M.TANK_FLANGE, float)
    inset = (front, passenger, rear, driver)                             # side k runs from corner k to corner k + 1
    middle = c.mean(0)
    lines = []
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]
        n = unit([-(b - a)[1], (b - a)[0]])
        n = n if n @ (middle - a) > 0 else -n
        lines.append((n, n @ a + inset[k]))
    corner = lambda k: np.linalg.solve(np.array([lines[k - 1][0], lines[k][0]]), [lines[k - 1][1], lines[k][1]])
    p = [corner(k) for k in range(4)]
    out = []
    for k in range(4):
        r = cut if cut and k == 1 else max(24.0, M.TANK_CORNERS[k] - .5 * (inset[k - 1] + inset[k]))
        u, v = unit(p[k - 1] - p[k]), unit(p[(k + 1) % 4] - p[k])
        half = np.arccos(np.clip(u @ v, -1, 1)) / 2
        start, end = p[k] + u * r / np.tan(half), p[k] + v * r / np.tan(half)
        centre = p[k] + unit(u + v) * r / np.sin(half)
        a, b = (start - centre) / r, (end - centre) / r
        turn = np.arccos(np.clip(a @ b, -1, 1))
        out.append(np.array([centre + r * (np.sin((1 - t) * turn) * a + np.sin(t * turn) * b) / np.sin(turn) for t in np.linspace(0, 1, steps + 1)]))
    rows = []
    for k in range(4):
        rows.append(out[k])
        a, b = out[k][-1], out[(k + 1) % 4][0]
        rows.append(a + (b - a) * np.linspace(0, 1, sides + 2)[1:-1, None])
    return np.vstack(rows)


def level(inset, height):
    """One ring of the tank. height: a number, or a function of x and z."""
    p = outline(*inset, None if callable(height) else np.interp(height, *np.array(M.TANK_CORNER_TOP, float).T))
    y = height(p[:, 0], p[:, 1]) if callable(height) else np.full(len(p), float(height))
    return np.stack([p[:, 0], y, p[:, 1]], 1)


def tank():
    f = M.TANK_FLOOR
    base = np.array([f[k] for k in ("front", "passenger", "rear", "driver")])
    floor = lambda up: lambda x, z: f["y"] + up + rise(z)
    seam = lambda up: lambda x, z: flange_height(x, z) + up
    rings = [level(base + g, floor(y)) for g, y in ((14, -1), (0, 0), (-20, 5), (-32, 14))]
    rings += [level((g,) * 4, seam(y)) for g, y in ((24, -10), (17, -1.6), (0, -1.6), (0, 1.6), (17, 1.6))]
    rings += [level(inset, seam(y) if y < 300 else y) for y, *inset in M.TANK_WALL]
    rings.append(level(np.add(M.TANK_WALL[-1][1:], 14), M.TANK_TOP))
    return loft(rings)


def ribs():
    """The pressed ribs along the top."""
    p = outline(*np.add(M.TANK_WALL[-1][1:], 14), M.TANK_CORNER_TOP[-1][1])
    x0, x1, z0, z1 = p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()
    out = []
    for share, a, b in ((.16, .10, .72), (.40, .10, .88), (.62, .10, .40), (.62, .52, .92)):                # across the car, and from the rear to the front
        x = x0 + share * (x1 - x0)
        r = lambda g: rounded(x - 15 + g, x + 15 - g, z0 + a * (z1 - z0) + g, z0 + b * (z1 - z0) - g, 15 - g, 5)
        out.append(loft([np.column_stack([r(g)[:, 0], np.full(len(r(g)), M.TANK_TOP - 1 + h), r(g)[:, 1]]) for g, h in ((0, 0), (3, 4), (8, 6))]))
    return join(*out)


def strap_path(body, x):
    """Round the tank from its front edge to its rear edge, taut against its skin from below."""
    z0, z1 = M.TANK_FLANGE[2][1], M.TANK_FLANGE[0][1]
    low = []
    for shift in (-15, 0, 15):                                           # the lowest skin across the strap's width
        zs = np.linspace(z1 - 4, z0 + 4, 60)
        rays = np.stack([np.full(len(zs), x + shift), np.zeros(len(zs)), zs], 1)
        spots, which, _ = body.ray.intersects_location(rays, np.tile([0, 1.0, 0], (len(zs), 1)), multiple_hits=False)
        order = np.argsort(zs[which])
        low.append(np.interp(zs, zs[which][order], spots[order, 1]))
    y, taut = np.min(low, axis=0) - 1.8, [0]
    while taut[-1] < len(zs) - 1:                                        # lower convex hull: always the next point with the steepest way down
        a = taut[-1]
        slope = (y[a + 1:] - y[a]) / (zs[a] - zs[a + 1:])
        taut.append(a + 1 + int(slope.argmin()))
    under = np.stack([np.full(len(taut), x), y[taut], zs[taut]], 1)
    front, rear = flange_height(x, z1), flange_height(x, z0)
    return np.vstack([[(x, max(front, y[0]) + 26, z1 + 13), (x, y[0] + 1, z1 + 7)], under, [(x, y[-1] + 1, z0 - 7), (x, max(rear, y[-1]) + 26, z0 - 13)]])


def wire_tie(hoses, z):
    """A wire twisted round both hoses, its loose ends hanging down."""
    a, b = (h[np.abs(h[:, 2] - z).argmin()] for h in hoses)
    loop = hull([(a[0], a[1], M.FUEL_HOSE_D / 2 + 1), (b[0], b[1], M.FUEL_HOSE_D / 2 + 1)], 16)
    ring = np.column_stack([loop, np.full(len(loop), z)])
    low = ring[ring[:, 1].argmin()]
    ends = [flow([low, low + (s * 4, -14, 3), low + (s * 9, -34, 10 * s), low + (s * 11, -52, 16 * s)], 12) for s in (1, -1)]
    return join(pipe(np.vstack([ring, ring[:2]]), 2, 6, open_ends=(False, False)), *[pipe(e, 2, 6, open_ends=(False, False)) for e in ends])


def line_clip(at, way):
    return put(join(band(8, 10.5, -6, 6), box((8, 24), (-3, 3), (-6, 6))), at, way)


def parts():
    body = tank()
    corners = []
    for x, z in ((-20, -1512), (-636, -2042), (-158, -2045)):            # ears for the screws
        corners.append(put(turned([(-1.6, 0), (-1.6, 15), (1.6, 15), (1.6, 0)]), (x, flange_height(x, z), z), (0, 1, 0)))
    yield Part("fuel-tank", "Fuel tank", "Tanque de combustible", join(body, ribs(), *corners), STEEL, "scan",
               "Floor, flange and sides in six photos, its hidden rear edge within 20 mm. The top is estimated: with it the tank holds 50 litres, the real one 54", (-.10, -.45, -.35), 6, [(169, "1")])
    for i, (at, side, es, fig) in enumerate(((M.TANK_STRAPS[0], "driver's side", "izquierda", "8"), (M.TANK_STRAPS[1], "passenger's side", "derecha", "7"))):
        path = strap_path(body, at)
        head = path[0]
        yield Part(f"fuel-tank-strap-{'left' if i == 0 else 'right'}", f"Fuel tank strap, {side}", f"Cinta de sujeción de tanque {es}",
                   join(strap(path, M.TANK_STRAP_W, 2, (1, 0, 0)), strap([head + (0, 0, 0), head + (0, 1, 16)], M.TANK_STRAP_W, 2.4, (1, 0, 0)), bolt(head + (0, 42, 9), (0, -1, 0), 8, 72, 50)), ZINC, "scan",
                   "Width and place in three photos; tension bolt from the drawing", (-.10 + (.08 if i == 0 else -.08), -.62, -.35), 4, [(169, fig), (169, "9"), (169, "11")], id="fuel-tank-strap")

    neck = flow(M.FILLER, 9)
    end, way = np.asarray(M.FILLER[-1], float), unit(M.FILLER_CAP_WAY)
    yield Part("fuel-filler-neck", "Fuel filler neck", "Caño de llenado de combustible", join(pipe(neck, M.FILLER_D, 28), band(M.FILLER_D / 2 - 2, M.FILLER_D / 2 + 3, -4, 0, end, way)), STEEL,
               "estimated", "Between the tank's rear corner and the flap; hidden in every photo", (-.42, -.10, -.35), 4, [(169, "1")])
    middle = end - way * 17
    line = [(-20, 27), (-18, 32), (-13, 33), (-11, 41), (0, 47), (11, 41), (13, 33), (18, 32), (20, 27)]
    yield Part("fuel-filler-seal", "Rubber seal round the filler neck, with two clamps", "Sello de tubo de llenado con abrazaderas",
               join(turned(line, middle, way, 40), band(33, 35, -18, -13, middle, way), band(33, 35, 13, 18, middle, way)), RUBBER, "drawing", "Form from the drawing, sized to the neck", (-.52, -.06, -.36), 3,
               [(169, "12"), (169, "13")])
    cap = [(-22, 0), (-22, 17), (-8, 21), (-6, 23), (0, 23), (0, 30), (5, 32), (10, 29), (12, 21), (15, 19), (15, 0)]
    yield Part("fuel-cap", "Fuel tank cap with lock", "Tapa de tanque de combustible", join(turned(cap, end, way, 40), box_on(end + way * 15, way)), "black plastic", "drawing",
               "Form from the drawing", (-.66, .02, -.36), 1, [(169, "14")])

    at = np.asarray(M.SENDER, float)
    tilt = unit((0, .32, .95))                                          # the front wall leans back above the seam
    ring = [(-3, 0), (-3, 33), (0, 34), (1, 30), (4, 30), (4, 0)]
    lugs = [put(box((-7, 7), (31, 38), (0, 3)), at, tilt, (np.cos(a), np.sin(a), 0)) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)]
    axes = frame(tilt)
    local = lambda p: at + axes @ np.asarray(p, float)
    tube = flow([local(p) for p in ((12, 6, 24), (12, 6, 0), (12, 2, -30), (6, -30, -60), (0, -66, -72), (0, -84, -73))], 9)
    outlet = flow([local(p) for p in ((12, 6, 4), (12, 7, 22), (12, 8, 38))], 9)
    back = flow([local(p) for p in ((-20, 8, 2), (-20, 9, 20), (-20, 10, 36))], 9)              # the return comes in here
    arm = flow([local(p) for p in ((-10, -4, -4), (-10, -8, -40), (-30, -6, -90), (-78, -20, -128))], 9)
    float_ = turned([(-15, 0), (-15, 14), (-13, 17), (-6, 18), (-5, 16.5), (5, 16.5), (6, 18), (13, 17), (15, 14), (15, 0)], local((-80, -20, -130)), axes[:, 0], 32)
    strainer = turned([(-12, 0), (-12, 10), (-10, 11), (10, 11), (12, 9), (15, 5), (15, 0)], local((0, -88, -73)), axes[:, 1], 28)
    yield Part("fuel-sender", "Fuel level sender with float, outlet pipe and strainer", "Emisor de nivel de combustible con tubo de salida y filtro",
               join(turned(ring, at, tilt), *lugs, pipe(tube, 8), pipe(outlet, 8), pipe(back, 8), pipe(arm, 2.6), put(box((-22, -4), (-14, 4), (-26, -3), 2), at, tilt), hexagon(7, 4, 13, local((-4, -16, 0)), tilt), float_, strainer),
               ZINC, "drawing", "Form from the drawing; its place in the front wall from the tank's drawing", (-.10, -.28, .04), 5, [(169, "2"), (169, "3"), (169, "4"), (169, "24")])
    note = "Seen under the passenger's side in four photos: rubber hose tied with wire where Ford had a steel pipe; the crossing under the engine is estimated"
    dense = [flow(h, 2, 6) for h in (M.SUPPLY_HOSE, M.RETURN_HOSE)]
    yield Part("fuel-supply-line", "Fuel line from tank to pump", "Conducto de combustible, tanque a bomba",
               join(pipe(flow(M.SUPPLY_HOSE, 12, 160), M.FUEL_HOSE_D), line_clip(M.FUEL_CLIP, (-.10, -.28, .95)), *[wire_tie(dense, z) for z in M.FUEL_TIES]), RUBBER, "scan", note, (-.20, -.34, 0), 3,
               [(169, "15"), (169, "23"), (169, "19")])
    yield Part("fuel-return-line", "Fuel return line from filter to tank", "Retorno de combustible, filtro a tanque", pipe(flow(M.RETURN_HOSE, 12, 160), M.FUEL_HOSE_D), RUBBER, "scan", note, (-.28, -.34, 0), 3,
               [(169, "27"), (169, "28")])
    f = M.FILTER
    at, way, r = np.asarray(f["at"], float), unit(f["way"]), f["across"] / 2
    line = [(-4, 0), (-4, f["flange"] / 2), (3, f["flange"] / 2), (4, r), (f["length"] - 4, r - .8), (f["length"], r - 4), (f["length"], 0)]
    stubs = []
    for a, b in M.FILTER_PORTS.values():
        a, b = np.asarray(a, float), np.asarray(b, float)
        stubs.append(pipe([a, b + unit(b - a) * 4], 9.5, 14))
    axis = lambda s: at + way * s
    cap = turned([(0, 0), (0, 6), (12, 6), (12, 0)], axis(f["length"] - 2) + frame(way)[:, 0] * -9, way, 18)
    foot = put(box((-4, 4), (-r - 14, -r + 2), (24, 44)), at, way)
    ends = [(M.PUMP_HOSE[1], np.subtract(M.PUMP_HOSE[2], M.PUMP_HOSE[0])), (M.RETURN_HOSE[1], np.subtract(M.RETURN_HOSE[2], M.RETURN_HOSE[0]))]
    clamps = [put(worm_clamp(15, 9, 24), p, w, (0, 1, 0)) for p, w in ends]
    yield Part("fuel-filter", "Fuel filter with return outlet", "Filtro de nafta con retorno", join(turned(line, at, way, 40), *stubs, cap, foot, *clamps), PLASTIC, "scan",
               "Triangulated in three photos within 3 mm; three hoses, so it sits between pump and carburettor", (.18, .22, .16), 2, [(261, "17"), (261, "23")])
    yield Part("fuel-hose-pump-to-filter", "Fuel hose from pump to filter", "Manguera de bomba a filtro de nafta", pipe(flow(M.PUMP_HOSE, 11), 15), RUBBER, "scan",
               "Scan near the filter, hidden towards the pump", (.22, .10, .16), 3, [(261, "18"), (261, "19")])


def box_on(at, way):
    """The flap over the cap's keyhole."""
    return put(box((-4, 4), (-9, 9), (0, 2.5), .8), at, way)
