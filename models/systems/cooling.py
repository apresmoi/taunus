"""Radiator, fan with its shroud, thermostat, radiator hoses and the overflow tank."""
import cadquery as cq
import numpy as np

import measurements as M
from part import Part, at
from shapes import band, bends, bolt, box, flow, frame, hexagon, hull, join, loft, mesh, pipe, put, rounded, slab, solid, strap, turned, unit, worm_clamp

BRASS, PLASTIC, RUBBER, ZINC, ALU = "painted brass", "black plastic", "rubber", "zinc plated steel", "aluminium"


def leaned(m):
    """Turns a mesh drawn upright into the radiator's real, leaning place."""
    a = np.radians(M.LEAN)
    y, z = M.LEAN_AT
    v = m.vertices
    dy, dz = v[:, 1] - y, v[:, 2] - z
    return mesh(np.stack([v[:, 0], y + dy * np.cos(a) + dz * np.sin(a), z - dy * np.sin(a) + dz * np.cos(a)], 1), m.faces)


def upright(point):
    """Where a real point lies in the upright drawing."""
    a = np.radians(M.LEAN)
    y, z = M.LEAN_AT
    dy, dz = point[1] - y, point[2] - z
    return np.array([point[0], y + dy * np.cos(a) - dz * np.sin(a), z + dy * np.sin(a) + dz * np.cos(a)])


def tank_along_x(xs, low, high, z0, z1, r=9.0):
    """A tank that runs across the car; its lower and upper edge may change with x."""
    rings = []
    for x, a, b in zip(xs, low, high):
        p = rounded(z0, z1, a, b, r, 5)
        rings.append(np.stack([np.full(len(p), x), p[:, 1], p[:, 0]], 1))
    return loft(rings)


def radiator():
    m = M.RADIATOR
    z0, z1 = m["z"]
    x, y = np.array(m["top"], float).T
    xs = np.r_[-x[::-1], x[1:]]
    high = np.r_[y[::-1], y[1:]]
    core_low, core_high = m["core"]
    parts = [tank_along_x(xs, np.full(len(xs), core_high), high, z0, z1), tank_along_x([-m["half"], m["half"]], [m["foot"]] * 2, [core_low] * 2, *m["foot_z"])]
    inner = m["half"] - 17
    t = M.RADIATOR_TUBES
    parts.append(box((-inner, inner), (core_low - 2, core_high + 2), (t["z"][0] + 1.4, t["z"][1] - 1.4)))
    for k in range(int(np.ceil((-inner + 4 - t["one_at"]) / t["pitch"])), int((inner - 4 - t["one_at"]) / t["pitch"]) + 1):       # the flat tubes, seen from the front and from behind
        tx = t["one_at"] + k * t["pitch"]
        parts.append(box((tx - 1, tx + 1), (core_low - 1, core_high + 1), t["z"]))
    for s in (1, -1):                                                    # side members with their mounting holes
        c = [(s * inner, z0 + 2), (s * m["half"], z0 + 2), (s * m["half"], z1 - 9), (s * inner, z1 - 9)]
        parts.append(loft([np.array([[px, py, pz] for px, pz in c]) for py in (core_low - 26, core_high + 16)]))
        parts.append(strap([(s * (m["half"] - 1), core_low + 30, z0), (s * (m["half"] + 20), core_low + 30, z0)], 60, 2, (0, 1, 0)))
        parts.append(strap([(s * (m["half"] - 1), core_high - 60, z0), (s * (m["half"] + 20), core_high - 60, z0)], 60, 2, (0, 1, 0)))
    for rx in M.RADIATOR_RIBS:
        top = np.interp(rx, xs, high)
        parts.append(pipe([(rx, top - 12, z0 - 1), (rx, top - 1.5, z0 + 4), (rx, top - 1.5, z1 - 4), (rx, top - 12, z1 + 1)], 8, 10, open_ends=(False, False)))
    cx, cy, cz = upright(M.RADIATOR_CAP["at"])
    parts.append(turned([(-32, 0), (-32, 22), (-15, 22), (-14, 27), (-11, 27), (-11, 0)], (cx, cy, cz), (0, 1, 0), 36))
    parts.append(pipe([(cx + 20, cy - 24, cz), (cx + 36, cy - 26, cz)], 7, 12))
    ix, iy, iz = upright(M.RADIATOR_INLET)
    parts.append(pipe([(ix, iy, iz + 6), (ix, iy, iz - 34)], 37, 28))
    ox, oy, oz = upright(M.RADIATOR_OUTLET)
    ex, ey, ez = upright(np.asarray(M.LOWER_HOSE[-2], float))
    parts.append(pipe([(ox, oy, z0 + 8), (ox, oy, oz), np.array([ox, oy, oz]) + unit((ex - ox, ey - oy, ez - oz)) * 16], 36, 28))
    parts.append(join(hexagon(12, 0, 12, (-222, m["foot"] + 16, z0), (0, 0, -1)), pipe([(-222, m["foot"] + 16, z0 - 10), (-222, m["foot"] + 4, z0 - 20)], 7, 10)))
    return leaned(join(*parts))


def cap():
    m = M.RADIATOR_CAP
    r, top = m["r"], m["at"]
    skin = turned([(-14, 0), (-14, r - 3), (-11, r), (-6, r), (-3, r - 4), (-2, r - 9), (-2, 14), (0, 11), (0, 0)], (0, 0, 0), (0, 1, 0), 48, (0, 0, 1))
    ears = [put(slab(hull([(0, 0, r - 7), (0, m["ears"] - 6, 6)]), -12, -8), (0, 0, 0), (0, 1, 0), way) for way in ((1, 0, .1), (-1, 0, -.1))]
    m = join(skin, *ears)
    return mesh(m.vertices + np.asarray(top, float), m.faces)


def shroud():
    """An arch with two legs that stands on a flat flange against the radiator."""
    s, side = M.SHROUD, M.SHROUD_SIDE
    z, back, r, half, low = s["z"], s["ring_z"], s["r"], s["half"], s["low"]

    def arch(shrink, foot):
        r1, x1 = r - shrink, side["x"] - shrink
        t = np.linspace(np.arccos(x1 / r1), np.pi - np.arccos(x1 / r1), 27)
        return [(x1, foot), *[(r1 * np.cos(a), s["y"] + r1 * np.sin(a)) for a in t], (-x1, foot)]

    inside = cq.Workplane("XY").polyline(arch(2.4, low - 20)).close().extrude(200).translate((0, 0, z - 150))
    plate = [(-half, low), (half, low), (half, 700), (222, 716), (205, 706), (-150, 706), (-150, 712), (-half, 712)]
    w = cq.Workplane("XY").polyline(plate).close().extrude(2.2).translate((0, 0, z - 2.2)).cut(inside)
    wall = cq.Workplane("XY").polyline(arch(0, low)).close().extrude(z - back).translate((0, 0, back)).cut(inside)
    for (x0, z0), (x1, z1) in (s["cut"], s["cut_right"]):                                      # its rear edge recedes towards the sides
        far = half + 30 if x1 > 0 else -half - 30
        wall = wall.cut(cq.Workplane("XZ", origin=(0, 900, 0)).polyline([(x0, z0 - 9), (x0, z0), (x1, z1), (far, z1), (far, z0 - 9)]).close().extrude(700))
    edge = side["edge"]
    for x0 in (150.0, -250.0):                                           # and towards the bottom of both legs
        wall = wall.cut(cq.Workplane("YZ", origin=(x0, 0, 0)).polyline([(edge[0][0], back - 20), *edge, (low - 30, edge[-1][1]), (low - 30, back - 20)]).close().extrude(100))
    tabs = [box((x - 14, x + 14), (y - 11, y + 11), (z - 2.2, z + 1.5)) for x, y in ((-half - 6, 640), (half + 6, 640), (-half - 6, 380), (half + 6, 380))]
    web = [(half - 4, 694), (178, 700), (174, 668)]                      # flat corner between the arch and the plate, driver's side
    corner = loft([np.array([[x, y, zz] for (x, y), zz in zip(web, (z - 1, z - 1, 1667 + g))]) + (0, g, 0) for g in (0, 2.4)])
    return leaned(join(solid(w.union(wall), .4, .16), *tabs, corner))


def blade(angle):
    """One blade of the fan, pointing up before it is turned."""
    f = M.FAN
    rings = []
    for share, chord, pitch in ((0, 62, 40), (.2, 64, 36), (.5, 66, 31), (.8, 66, 27), (.97, 60, 25), (1, 52, 25)):
        y = f["hub"] / 2 - 6 + share * (f["across"] / 2 - f["hub"] / 2 + 6)
        t = np.linspace(-.5, .5, 7)
        camber = 7 * (.25 - t ** 2)
        c, s = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
        thick = np.array([.6, 1.6, 2.1, 2.2, 2.0, 1.5, .6])
        up = np.stack([t * chord * c - (camber + thick) * s, np.full(7, y), t * chord * s + (camber + thick) * c], 1)
        down = np.stack([t * chord * c - (camber - thick) * s, np.full(7, y), t * chord * s + (camber - thick) * c], 1)
        rings.append(np.vstack([up, down[::-1]]))
    m = loft(rings)
    c, s = np.cos(angle), np.sin(angle)
    v = m.vertices
    return mesh(np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1), m.faces)


def fan():
    f = M.FAN
    r = f["hub"] / 2
    middle = (f["z"][0] + f["z"][1]) / 2
    hub = turned([(-17, 0), (-17, 30), (-14, 32), (-14, r - 6), (-20, r - 5), (-20, r), (18, r), (18, r - 5), (-4, r - 6), (-4, 0)], (0, 0, 0), (0, 0, 1), 48)
    ribs = [put(box((-1.5, 1.5), (14, r - 4), (-5, 10)), (0, 0, 0), (0, 0, 1), (np.sin(a), np.cos(a), 0)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    blades = [blade(a) for a in np.linspace(0, 2 * np.pi, f["blades"], endpoint=False)]
    bolts = [bolt((22.5 * np.cos(a), 22.5 * np.sin(a), -4), (0, 0, -1), 8, 43) for a in np.radians((45, 135, 225, 315))]      # through the pulley into the pump's hub
    m = join(hub, *ribs, *blades)
    way, at = np.array(f["way"]), np.array(f["at"])
    back, wide = f["back"] - middle, f["spacer"]
    spacer = turned([(back + 15, 0), (back + 15, 8.6), (back, 8.6), (back, wide), *((-25.5 + 8 * np.sin(a), wide - 8 + 8 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 5)), (-17.5, 0)], sides=48)
    place = lambda part: put(part, at + (middle - at[2]) / way[2] * way, way)
    return place(m), place(join(spacer, *bolts))


def overflow_tank():
    m = M.OVERFLOW_TANK
    (x0, x1), (z0, z1), (y0, y1) = m["x"], m["z"], m["y"]
    hx, hz = m["hole"]
    w = cq.Workplane("XY").box(x1 - x0, z1 - z0, y1 - y0).edges("|Z").fillet(16).edges(">Z or <Z").fillet(9)
    w = w.translate(((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2))
    top = cq.Workplane("XY").center(hx, hz).circle(m["hole_r"] + 5).extrude(4).translate((0, 0, y1 - 1))
    w = w.union(top)
    inside = cq.Workplane("XY").box(x1 - x0 - 5, z1 - z0 - 5, y1 - y0 - 5).edges("|Z").fillet(13).translate(((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2))
    w = w.cut(inside).cut(cq.Workplane("XY").center(hx, hz).circle(m["hole_r"]).extrude(30).translate((0, 0, y1 - 12)))
    s = solid(w, .3, .4)
    v = s.vertices[:, [0, 2, 1]]                                         # drawn lying down: its height was along z
    lift = np.where(v[:, 1] > y1 - 60, (v[:, 0] - (x0 + x1) / 2) * .09, 0)          # the top slopes down towards the engine
    v = v + np.stack([np.zeros(len(v)), lift, np.zeros(len(v))], 1)
    shelf = strap([(x0 + 14, y0 - 1.5, (z0 + z1) / 2), (x1 + 3, y0 - 1.5, (z0 + z1) / 2), (x1 + 3, y0 + 74, (z0 + z1) / 2), (x1 + 24, y0 + 78, (z0 + z1) / 2)], 46, 2.5, (0, 0, 1))
    return join(mesh(v, s.faces[:, ::-1]), shelf)


def parts():
    yield Part("radiator", "Radiator", "Radiador", radiator(), BRASS, "scan", "Top tank from the scan: 524 x 50 mm. 19 tubes of its core seen under the bumper in two photos: 10.1 mm apart, leaning 3.7 degrees. Its lower tank is hidden, its height comes from the lower hose", (0, .10, .34), 7, [(167, "1")])
    yield Part("radiator-cap", "Radiator cap", "Tapa de radiador", cap(), "rusty steel", "scan", "66 mm across, 78 over its ears", (.02, .36, .36), 1, [(167, "5")])
    yield Part("fan-shroud", "Fan shroud", "Deflector de radiador", shroud(), PLASTIC, "scan", "Its arch fits a circle of 472 mm on the scan, the tapering leg on the driver's side 162014 and 161655 within 2 mm; the other leg is its mirror image", (0, .24, .22), 6, [(167, "2")])
    wheel, spacer = fan()
    yield Part("fan", "Fan, six blades", "Paleta de ventilador", wheel, PLASTIC, "estimated", "Hidden behind the shroud in every photo; blades and proportions from a shop photo, sized to fit between belts and radiator", (0, .02, .22), 5, [(259, "6")])
    yield Part("fan-spacer", "Spacer between fan and water pump pulley, with bolts", "Separador de paleta con tornillos",
               spacer, ALU, "scan", "90 mm across and 20 mm thick with a rounded edge, in three photos taken into the dark behind the radiator, 1 mm", (0, .02, .12), 4, [(259, "8"), (259, "7")])
    yield Part("radiator-hose-upper", "Upper radiator hose", "Manguera superior de radiador", pipe(flow(M.UPPER_HOSE, 9), M.UPPER_HOSE_D, 28), RUBBER, "scan", "Centre line fitted to 6,200 points of the scan, 1 mm", (-.04, .34, .16), 3, [(167, "6")])
    lower = bends(M.LOWER_HOSE, M.LOWER_HOSE_BENDS)
    yield Part("radiator-hose-lower", "Lower radiator hose", "Manguera inferior de radiador", pipe(lower, M.LOWER_HOSE_D, 28), RUBBER, "scan", "Outlines in six photos, half of the points within 1 mm", (-.02, -.26, .20), 3, [(167, "7")])
    clamp = worm_clamp(M.UPPER_HOSE_D, 12, 36)
    u = np.asarray(M.UPPER_HOSE, float)
    spots = (("upper-engine", "upper hose at the engine", "superior, lado motor", (u[2] * .7 + u[1] * .3), u[3] - u[1], (-.12, .64, .76), (-.02, .42, .10), 2),
             ("upper-radiator", "upper hose at the radiator", "superior, lado radiador", u[-1] * .5 + u[-2] * .5, u[-1] - u[-2], (1, .3, 0), (-.08, .42, .22), 2),
             ("lower-engine", "lower hose at the pump", "inferior, lado bomba", lower[0] * .55 + lower[1] * .45, lower[1] - lower[0], (0, .3, -1), (-.10, -.30, .10), 2),
             ("lower-radiator", "lower hose at the radiator", "inferior, lado radiador", lower[-1] * .8 + lower[-2] * .2, lower[-1] - lower[-2], (0, 1, 0), (.06, -.30, .26), 2))
    for node, name, es, p, way, screw, explode, step in spots:
        yield Part(f"radiator-hose-clamp-{node}", f"Hose clamp, {name}", f"Abrazadera de manguera {es}", clamp, ZINC, "scan" if "upper" in node else "estimated", "Worm clamp as on the upper hose", explode, step, [(167, "8")],
                   "radiator-hose-clamp", "radiator-hose-clamp", at(p, frame(way, screw)))

    f = np.asarray(M.THERMOSTAT_FLANGE, float)
    way = unit(M.FAN["way"])                                              # square to the engine, which stands nose up
    axes = frame(way)
    bx, by = M.THERMOSTAT_BOLT
    outline = hull([(0, 0, 24), (bx, by, 9.5), (-bx, -by, 9.5)])
    neck = flow(M.THERMOSTAT_NECK, 6)
    housing = join(slab(outline, 0, 8, f, way, holes=[(bx, by, 4.5), (-bx, -by, 4.5), (0, 0, 20)], edge=1), turned([(7, 0), (7, 23.5), (16, 23.5), (24, 21), (28, 17), (28, 0)], f, way, 32), pipe(neck, M.THERMOSTAT_NECK_D, 28),
                   *[bolt(f + axes @ np.array([s * bx, s * by, 8]), -way, 8, 9) for s in (1, -1)], pipe(flow(M.HEATER_NIPPLE, 9), 18, 18),
                   slab(outline * .97, -1, 0, f, way, holes=[(0, 0, 20)]))
    yield Part("thermostat-housing", "Thermostat housing (water outlet) with gasket", "Salida de agua con junta", housing, ALU, "estimated", "Hidden in every photo; set between the cylinder head's front and the ends of its two hoses on the scan", (-.12, .22, .16), 4, [(257, "9"), (257, "10"), (257, "11")])
    inside = lambda *p: f + axes @ np.array(p, float)
    legs = [strap([inside(dx, dy, 3), inside(dx * .72, dy * .72, 12), inside(dx * .2, dy * .2, 17)], 7, 1.2, axes @ np.array([dy, -dx, 0.0])) for dx, dy in ((15, 0), (-15, 0))]
    yield Part("thermostat", "Thermostat", "Termostato", join(turned([(1, 0), (1, 19.6), (2.4, 19.6), (3, 15), (6, 13), (7, 6), (13, 6), (14, 4), (14, 0)], f, way, 32), *legs), "brass", "estimated", "Common 54 mm type, drawn smaller to stay inside the housing", (-.12, .21, .13), 5,
               [(257, "12")])

    yield Part("overflow-tank", "Coolant overflow tank with its bracket", "Depósito de reserva de radiador con soporte", overflow_tank(), "yellowed plastic", "scan", "122 x 119 mm, scan; its bottom and the bracket under it estimated. Its cap is missing on this car", (.22, .22, .20), 3, [(168, "19"), (168, "20")])
    yield Part("overflow-hose", "Hose from radiator cap to overflow tank", "Manguera de radiador a depósito de reserva", pipe(flow(M.OVERFLOW_HOSE, 11), 10.5, 14), RUBBER, "scan", "Scan and photo 151125: it just hangs in the open tank", (.14, .34, .28), 2)
