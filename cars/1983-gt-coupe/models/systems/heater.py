"""Heater: case, blower, core, water pipes and hoses, controls, and the box that spreads the air in the cabin."""
import cadquery as cq
import numpy as np
from shapely.geometry import Polygon, box as area

import measurements as M
from part import Part
from shapes import band, bends, bolt, box, flow, frame, hexagon, hull, join, loft, mesh, outwards, pipe, put, rounded, slab, solid, strap, turned, unit, worm_clamp

PLASTIC, RUBBER, ZINC, STEEL, BRASS = "black plastic", "rubber", "zinc plated steel", "blackened steel", "painted brass"
WALL = 2.5


def flat(polygon):
    return [tuple(map(float, p)) for p in list(polygon.exterior.coords)[:-1]]


def case():
    """An open box against the bulkhead: plan and top edge from the scan, hollow, with holes for blower, core and air."""
    plan = Polygon([(x, z) for x, z in M.HEATER_PLAN]).buffer(0)
    fall = np.array(M.HEATER_FALL, float).T
    top = lambda z: [(x, y - float(np.interp(x, *fall)) * (z - 868)) for x, y in M.HEATER_TOP]
    side = lambda z: Polygon(top(z) + [(M.HEATER_TOP[-1][0], M.HEATER_BOTTOM), (M.HEATER_TOP[0][0], M.HEATER_BOTTOM)])
    # Plan lies in x and z, side in x and y: CadQuery draws the plan in its XZ plane, whose normal is -y.
    raise_plan = lambda p, y0, y1: cq.Workplane("XZ", origin=(0, y0, 0)).polyline(flat(p)).close().extrude(-(y1 - y0))
    along = lambda p, z0, z1: cq.Workplane("XY", origin=(0, 0, z0)).polyline(flat(p(z0))).close().workplane(offset=z1 - z0).polyline(flat(p(z1))).close().loft(ruled=True)
    outer = raise_plan(plan, M.HEATER_BOTTOM, 880).intersect(along(side, 860, 1100))
    inner_plan = plan.buffer(-WALL, join_style="mitre").union(area(plan.bounds[0] + WALL, 840, plan.bounds[2] - WALL, 880)).buffer(0)
    inner_side = lambda z: side(z).buffer(-WALL, join_style="mitre")
    inner = raise_plan(inner_plan, M.HEATER_BOTTOM + WALL, 880).intersect(along(inner_side, 840, 1100))
    w = outer.cut(inner)
    bx, by = M.BLOWER["at"][:2]
    w = w.cut(cq.Workplane("XY", origin=(bx, by, 930)).circle(M.BLOWER["plate_r"] - 14).extrude(60))
    origin, axes = core_place()
    slot = cq.Workplane(cq.Plane(origin=tuple(origin), xDir=tuple(axes[:, 0]), normal=tuple(axes[:, 2])))
    w = w.cut(slot.rect(M.HEATER_CORE["thick"], M.HEATER_CORE["y"][1] - M.HEATER_CORE["y"][0]).extrude(20, both=True))
    w = w.cut(cq.Workplane("XY").box(150, 20, 78).translate((-110, M.HEATER_BOTTOM, 925)))
    skin = solid(w, .4, .4)
    inner = origin - axes[:, 2] * M.HEATER_CORE["long"] - axes[:, 0] * 30                    # a wall leads the air from the blower into the core
    wall = strap([(inner[0], 654, inner[2] - 26), (inner[0], 846, inner[2] - 26)], 58, 2.2, (0, 0, 1))
    rim = [box((-528, 80), (M.HEATER_BOTTOM - 1, M.HEATER_BOTTOM + 7), (858, 868)), box((-529, -522), (M.HEATER_BOTTOM, 812), (858, 868)), box((74, 82), (M.HEATER_BOTTOM, 710), (858, 868))]
    return join(skin, wall, *rim)


# The blower's parts are drawn round its axis: z = 0 on the outside of the case, forwards is positive.
def on_blower(m):
    return put(m, M.BLOWER["at"], M.BLOWER["way"])


def blower_plate():
    b = M.BLOWER
    r, (foot, face), deep = b["plate_r"], b["dome_r"], b["dome"]
    line = [(-6, 0), (-6, foot - 8), (-3, foot + 14), (-3, r - 12), (0, r), (3, r), (3, r - 9), (5, foot + 12), (8, foot + 2), (deep - 12, foot - 5), (deep - 3, face + 4), (deep, face - 3), (deep, 0)]
    ribs = [strap([(np.cos(a) * (foot - 8), np.sin(a) * (foot - 8), 14), (np.cos(a) * (r - 6), np.sin(a) * (r - 6), 4)], 20, 2.6, (0, 0, 1)) for a in np.radians((80, 98, 196, 214, 322, 340))]
    screws = [bolt((np.cos(a) * (r - 8), np.sin(a) * (r - 8), 4), (0, 0, -1), 5, 12) for a in np.radians((89, 205, 331))]
    return on_blower(join(turned(line, sides=56), *ribs, *screws, hexagon(14, deep - 1, deep + 5)))


def blower_motor():
    line = [(-34, 0), (-34, 9), (-31, 12), (-29, 33), (-26, 38), (17, 38), (20, 35), (24, 14), (24, 0)]
    plug = box((20, 34), (-34, -22), (18, 38), 2)
    return on_blower(join(turned(line, sides=40), turned([(-74, 0), (-74, 4), (-33, 4), (-33, 0)], sides=14), plug))


def wheel():
    w = M.BLOWER_WHEEL
    r, z0 = w["across"] / 2, -98.0
    z1 = z0 + w["long"]
    cone = turned([(z1 - 3, 0), (z1 - 3, r), (z1, r), (z1 - 1, 40), (z1 - 16, 13), (z1 - 40, 11), (z1 - 40, 0)], sides=48)
    blades = []
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        path = [(np.cos(a + t * .55) * (26 + t * (r - 27)), np.sin(a + t * .55) * (26 + t * (r - 27)), z1 - 3 - w["long"] * .5) for t in np.linspace(0, 1, 6)]
        blades.append(strap(path, w["long"] - 6, 1.8, (0, 0, 1)))
    return on_blower(join(cone, band(r - 5, r, z0, z0 + 2.5, sides=48), *blades))


def core_place():
    """Origin and axes of the core: x across its thickness, y up, z the way it slides out."""
    c = M.HEATER_CORE
    x, z = c["plate"]
    a, b = c["way"]
    return np.array([x, sum(c["y"]) / 2, z]), np.stack([unit((b, 0, -a)), np.array([0, 1.0, 0]), unit((a, 0, b))], 1)


def core():
    """Fins and flat tubes between two tanks, its two pipes, and the plate that closes the case in front of it."""
    c = M.HEATER_CORE
    origin, axes = core_place()
    half, h, deep = c["thick"] / 2 - 3, (c["y"][1] - c["y"][0]) / 2 - 3, -c["long"]
    parts = [box((-half, half), (h - 22, h), (deep, -4), 5), box((-half, half), (-h, -h + 22), (deep, -4), 5), box((-half + 4, half - 4), (-h + 20, h - 20), (deep + 2, -6))]
    parts += [box((-half + 2.5, half - 2.5), (-h + 20, h - 20), (z - 1, z + 1)) for z in np.linspace(deep + 8, -12, 20)]
    holes = []
    for stub in M.CORE_STUBS:
        end = axes.T @ (np.asarray(stub, float) - origin)
        holes.append((end[0], end[1], 11))
        parts.append(pipe([(end[0], end[1], -14), end + (0, 0, 2)], 19, 20))
    plate = slab([(-37, -h - 8), (37, -h - 8), (37, h + 8), (-37, h + 8)], .4, 2.6, holes=holes)
    screws = [bolt((x, y, 2.6), (0, 0, -1), 5, 12) for x in (-31, 31) for y in (-h + 14, h - 14)]
    m = join(*parts, plate, *screws)
    return mesh(m.vertices @ axes.T + origin, m.faces)


def water_tee(ends, across=20.0):
    a, b, branch = (np.asarray(p, float) for p in ends)
    way = unit(b - a)
    middle = (a + b) / 2
    return join(pipe([a - way * 14, b + way * 14], across, 20), pipe([middle, branch - unit(branch - middle) * 2, branch + unit(branch - middle) * 10], 13, 14))


def control():
    top, low, far = (np.asarray(M.CONTROL[k], float) for k in ("top", "low", "far"))
    right, up = far - low, top - low                                    # seen from the seats: from its left end to its right end
    wide, high = np.linalg.norm(right), np.linalg.norm(up)
    x, y = unit(right), unit(up - unit(right) * (up @ unit(right)))
    z = np.cross(x, y)                                                   # towards the seats
    if z[2] > 0:
        z = -z
    centre = (low + far) / 2 + y * high / 2
    axes = np.stack([-x if np.linalg.det(np.stack([x, y, z], 1)) < 0 else x, y, z], 1)
    to = lambda m: mesh(m.vertices @ axes.T + centre, m.faces)
    deep = M.CONTROL["deep"]
    edge = rounded(-wide / 2, wide / 2, -high / 2, high / 2, 4)
    tray = to(join(slab(edge, -deep - 2.5, -deep), loft_ring(edge, 2.0, -deep, 1.5)))
    back = [to(box((-wide * .42, wide * .42), (-4, -2), (-deep - 92, -deep - 2))), to(box((-wide * .40, wide * .40), (-high * .40, high * .40), (-deep - 9, -deep - 2)))]
    slots = [to(box((a, b), (y_ - 1.2, y_ + 1.2), (-deep - .4, -deep + .8))) for a, b, y_ in ((-70, 5, 9), (12, 72, 9), (-40, 40, -9.5))]
    knobs, levers = [], []
    for p in M.CONTROL_KNOBS:
        q = axes.T @ (np.asarray(p, float) - centre)
        front = min(q[2], -4.0)
        knobs.append(to(join(box((q[0] - 12, q[0] + 12), (q[1] - 5.5, q[1] + 5.5), (-deep + 1.5, front), 1.4), *[box((q[0] + t - .6, q[0] + t + .6), (q[1] - 5, q[1] + 5), (front - 1, front + .8)) for t in np.arange(-9, 10, 3)])))
        levers.append(to(strap([(q[0], q[1], -deep + 3), (q[0], q[1], -deep - 10), (q[0] * .6, 2, -deep - 26), (q[0] * .3, 2, -deep - 86)], 8, 2, (0, 1, 0))))
    return join(tray, *slots, *back, *levers), join(*knobs), to


def loft_ring(edge, wall, z0, z1):
    """A wall round an outline, seen in the opening of the dashboard."""
    inner = edge * (1 - 2 * wall / np.ptp(edge, axis=0))
    rows = [np.column_stack([p, np.full(len(p), z)]) for p, z in ((inner, z0), (edge, z0), (edge, z1), (inner, z1))]
    n = len(edge)
    i = np.arange(n)
    j = (i + 1) % n
    faces = np.vstack([np.vstack([np.stack([n * k + i, n * k + j, n * ((k + 1) % 4) + j], 1), np.stack([n * k + i, n * ((k + 1) % 4) + j, n * ((k + 1) % 4) + i], 1)]) for k in range(4)])
    return outwards(mesh(np.vstack(rows), faces))


def cabin_box():
    b = M.CABIN_BOX
    x0, x1 = b["x"]
    w = cq.Workplane("XY").polyline([(-z, y) for z, y in b["side"]]).close().extrude(x1 - x0).edges("|Z").fillet(5)
    m = put(solid(w, .4, .4), (x0, 0, 0), (1, 0, 0), (0, 1, 0))
    z, y = b["outlets"]
    ducts = [strap([(x, y + 20, z + 52), (x + s * 34, y + 26, z + 48)], 64, 32, (0, 0, 1)) for x, s in ((x1, 1), (x0, -1))]                  # to the windscreen's nozzles
    feet = [box((x - 30, x + 30), (486, 520), (z - 6, z + 40), 4) for x in np.linspace(x0 + 40, x1 - 40, 3)]
    return join(m, *ducts, *feet)


def hose(points, across, turn=10.0):
    return pipe(flow(points, turn), across)


def parts():
    yield Part("heater-case", "Heater case", "Carcasa de calefactor", case(), PLASTIC, "scan", "Plan, top and front from the scan; hollow inside, as the drawing shows it", (-.14, .42, -.06), 6, [(47, "2"), (47, "3")])
    yield Part("heater-blower-plate", "Blower mounting plate", "Placa de motor ventilador", blower_plate(), PLASTIC, "scan", "204 mm across, scan", (-.18, .42, .26), 2, [(47, "10"), (47, "14")])
    yield Part("heater-blower-motor", "Heater fan motor", "Motor de calefactor", blower_motor(), ZINC, "drawing", "Form from the drawing, sized to the dome of its plate", (-.18, .42, .17), 3, [(47, "7"), (47, "9")])
    yield Part("heater-blower-wheel", "Heater fan wheel", "Turbina de calefactor", wheel(), PLASTIC, "drawing", "Form from the drawing, sized to the case", (-.18, .42, .08), 4, [(47, "8")])
    yield Part("heater-core", "Heater core with its cover plate", "Radiador de calefactor con placa", core(), BRASS, "drawing", "It stands diagonally in the bulge of the case, which gives its height and thickness, 196 x 50 mm; its two pipes from the scan", (-.10, .42, .38), 5, [(47, "5a"), (47, "4"), (47, "5")])
    yield Part("heater-distribution-box", "Air distribution box behind the dashboard", "Caja de distribución de aire", cabin_box(), PLASTIC, "estimated", "Hidden; form from the drawing", (-.10, .05, -.36), 6, [(47, "23"), (47, "26")])

    along = (0, 0, 1)
    upper, lower = flow(M.HEATER_PIPE_UPPER, 9), flow(M.HEATER_PIPE_LOWER, 9)
    d = M.HEATER_PIPE_D
    yield Part("heater-pipe-upper", "Heater water pipe, upper (return)", "Tubo salida agua de calefactor", join(pipe(upper, d, 18), pipe(flow(M.HEATER_BRANCH, 9), 15, 16)), STEEL, "scan", "Scan, 1 mm", (-.16, .40, .10), 3, [(47, "36")])
    yield Part("heater-pipe-lower", "Heater water pipe, lower (feed)", "Tubo entrada agua de calefactor", pipe(lower, d, 18), STEEL, "scan", "Scan, 1 mm", (-.22, .34, .10), 3, [(47, "37")])
    clips = []
    for z in (1205, 1428):
        p = np.array([np.interp(z, upper[:, 2], upper[:, k]) for k in range(3)])
        q = np.array([np.interp(z, lower[:, 2], lower[:, k]) for k in range(3)])
        out = np.array([-1.0, 0, 0])
        path = [p + (6, d / 2 + 2, 0), p + (-4, d / 2 + 1.6, 0), p + (-d / 2 - 1.6, 2, 0), p + (-d / 2 + 1, -d / 2 - 2, 0), (p + q) / 2 + (-3, 0, 0), q + (-d / 2 + 1, d / 2 + 2, 0), q + (-d / 2 - 1.6, -2, 0), q + (-4, -d / 2 - 1.6, 0), q + (6, -d / 2 - 2, 0)]
        clips += [strap(path, 20, 1.8, along), bolt((p + q) / 2 + (-5, 0, 0), -out, 6, 16)]
    yield Part("heater-pipe-clips", "Clips of the heater pipes", "Clips de tubos de calefactor", join(*clips), ZINC, "scan", "Seen in 161553 and 161555", (-.28, .40, .10), 2, [(47, "38"), (47, "39")])

    h = M.HEATER_HOSE_D
    yield Part("heater-hose-return", "Heater hose, core to upper pipe", "Manguera de calefactor, salida", join(hose(M.HOSE_RETURN_U, h), hose(M.HOSE_RETURN_A, h - 2), water_tee(M.TEE_RETURN)), RUBBER, "scan",
               "Scan, 1 mm. In two pieces with a steel tee between them, which is not in the catalogue", (-.20, .52, .30), 2, [(47, "18")])
    yield Part("heater-hose-feed", "Heater hose, lower pipe to core", "Manguera de calefactor, entrada", join(hose(M.HOSE_FEED_U, h), water_tee(M.TEE_FEED), hose(M.HOSE_FEED_JOINT, h)), RUBBER, "scan", "Scan, 1 mm; steel tee as in the other hose", (-.30, .30, .30), 2, [(47, "18")])
    yield Part("heater-hose-bypass", "Bypass hose between the two heater hoses", "Manguera de derivación de calefactor", hose(M.HOSE_BYPASS, M.HEATER_BYPASS_D), RUBBER, "scan", "Scan, 1 mm; not in the catalogue. This car has no heater valve", (-.36, .42, .34), 1)
    yield Part("heater-hose-feed-front", "Heater hose, thermostat housing to lower pipe", "Manguera de termostato a tubo de calefactor", hose(M.HOSE_FEED_FRONT, 28), RUBBER, "scan", "Scan down to y 706", (-.24, .36, .20), 2, [(47, "18")])
    yield Part("heater-hose-return-front", "Heater hose, upper pipe to water pump", "Manguera de tubo de calefactor a bomba de agua", hose(M.HOSE_RETURN_FRONT, 23), RUBBER, "estimated", "Hidden behind the compressor", (-.30, .26, .20), 2, [(47, "18")])
    yield Part("choke-hose-feed", "Water hose from heater pipe to automatic choke", "Manguera de agua a cebador", hose(M.HOSE_CHOKE, 24), RUBBER, "scan", "Scan as far as the air filter covers it, then three photos", (.02, .46, .04), 3, [(47, "18"), (168, "18")])
    yield Part("choke-hose-return", "Second water hose of the automatic choke", "Segunda manguera de agua de cebador", hose(M.HOSE_CHOKE_BACK, 21), RUBBER, "scan", "First 6 cm in three photos; where it ends under the intake manifold is hidden, so that end is a guess", (.12, .42, .04), 3, [(168, "18")])
    ends = [(M.HOSE_RETURN_U, 1, h, (0, 1, .6)), (M.HOSE_RETURN_U, -2, h, (0, 1, 0)), (M.HOSE_RETURN_A, 0, h - 2, (0, 1, 0)), (M.HOSE_RETURN_A, -1, h - 2, (0, 1, 0)), (M.HOSE_FEED_U, 0, h, (-.4, .8, 0)), (M.HOSE_FEED_U, -1, h, (-.3, 1, 0)),
            (M.HOSE_FEED_JOINT, 0, h, (-.3, 1, 0)), (M.HOSE_FEED_FRONT, 0, 28, (-1, .2, 0)), (M.HOSE_CHOKE, 0, 24, (0, 1, .4))]
    clamps = []
    for points, k, across, screw in ends:
        path = np.asarray(points, float)
        i = k % len(path)
        way = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        shift = unit(way) * (9 if i == 0 else -9 if i == len(path) - 1 else 0)
        clamps.append(put(worm_clamp(across, 10, 24), path[i] + shift, way, screw))
    yield Part("heater-hose-clamps", "Clamps of the heater hoses", "Abrazaderas de mangueras de calefactor", join(*clamps), ZINC, "scan", "Seen in 161551, 161553 and 161555", (-.24, .56, .34), 1, [(47, "19")])

    panel, knobs, to = control()
    yield Part("heater-control", "Heater control with panel, levers and knobs", "Control de calefactor", join(panel, knobs), PLASTIC, "scan",
               "Opening and two knobs triangulated within 1 mm: 166 x 44 mm; the third knob and what lies behind the panel from the drawing", (-.02, .16, -.40), 2, [(45, "1"), (45, "3"), (45, "4"), (45, "5")])
    resistor = to(join(box((-34, 34), (4, 12), (-112, -90), 1.5), *[box((x - 3, x + 3), (12, 24), (-104, -103)) for x in (-18, -6, 14)]))
    yield Part("heater-blower-resistor", "Resistor for the blower speeds", "Resistor de control de calefactor", resistor, "ceramic", "drawing", "On the control's lever plate, as drawn", (-.02, .26, -.36), 4, [(45, "13")])
    yield Part("heater-control-cables", "Cables of the heater control", "Cables de control de calefactor", join(*[pipe(flow(c, 11), 5, 8, open_ends=(False, False)) for c in M.CONTROL_CABLES]), RUBBER, "estimated", "Hidden behind the dashboard", (-.08, .12, -.30), 5,
               [(45, "6"), (45, "7"), (45, "8")])
