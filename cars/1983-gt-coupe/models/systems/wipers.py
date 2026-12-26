"""Wiper motor with its linkage, and the windscreen washer. The arms and blades belong to the body group."""
import cadquery as cq
import numpy as np

import measurements as M
from part import Part, at
from shapes import band, bends, bolt, box, flow, frame, hexagon, hull, join, loft, mesh, pipe, put, rounded, slab, solid, strap, turned, unit

STEEL, ZINC, PLASTIC, RUBBER = "painted steel", "zinc plated steel", "black plastic", "rubber"
SPINDLE = unit((0, .82, .57))                # across the windscreen's foot
LEVER = unit((0, -.57, .82))


def motor():
    m = M.WIPER_MOTOR
    a, way, r = np.asarray(m["at"], float), unit(m["way"]), m["across"] / 2
    can = turned([(0, 0), (0, r - 2), (2, r), (m["long"] - 6, r), (m["long"] - 1, r - 5), (m["long"], r - 12), (m["long"], 9), (m["long"] + 5, 8), (m["long"] + 5, 0)], a, way, 44)
    straps = [band(r, r + 1.4, z, z + 7, a, way, 44) for z in (8, m["long"] - 22)]
    g, shaft = np.asarray(M.WIPER_GEAR, float), unit(np.subtract(M.WIPER_CRANK, M.WIPER_GEAR) * (0, 1, 1) + (0, 0, -.001))
    house = turned([(-14, 0), (-14, 30), (-11, 34), (12, 34), (16, 30), (18, 14), (18, 0)], g, shaft, 40)
    neck = pipe([a + way * 8, (a + g) / 2 + way * 2, g], 46, 24, open_ends=(False, False))
    out = turned([(16, 0), (16, 9), (22, 9), (24, 6), (34, 6), (34, 0)], g, shaft, 24)
    feet = [put(join(box((-7, 7), (30, 46), (10, 16)), turned([(9, 0), (9, 8), (17, 8), (17, 0)], (0, 41, 0), (0, 0, 1), 20)), g, shaft, (np.cos(t), np.sin(t), 0)) for t in np.radians((90, 210, 330))]
    return join(can, *straps, house, neck, out, *feet), g, shaft


def cover():
    c, m = M.WIPER_COVER, M.WIPER_MOTOR
    a, way, r = np.asarray(m["at"], float), unit(m["way"]), c["r"]
    long = c["length"]
    outer = [(-14, r), (long - 26, r - 1), (long - 10, r - 6), (long - 2, r - 18), (long, r - 32), (long, 0)]
    inner = [(long - 2.5, 0), (long - 2.5, r - 33), (long - 4.5, r - 20), (long - 12, r - 8.5), (long - 27, r - 3.5), (-14, r - 2.5)]
    shell = _shell(outer, inner, a, way)
    R, up = c["lobe_r"], unit(c["lobe_way"])
    line = [(R, -46), (R, -9), (R - 3, -3), (R - 9, 0), (0, 0), (0, -2.5), (R - 10, -2.5), (R - 5, -5), (R - 2.5, -10), (R - 2.5, -46)]
    lobe = cq.Workplane(cq.Plane(origin=c["lobe"], xDir=(1, 0, 0), normal=tuple(np.cross((1, 0, 0), up)))).polyline(line).close().revolve(360, (0, 0, 0), (0, 1, 0))
    (y, z), (x, _, _) = c["lobe_end"], c["lobe"]
    return join(shell, solid(lobe.intersect(cq.Workplane("XY").box(160, 100, 100).translate((x, y - 50, z + 50)))))


def _shell(outer, inner, a, way, sides=44):
    """A thin cup: outer skin from its rim to its pole, inner skin back to the rim."""
    t = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = lambda z, r: np.array([[0, 0, z]]) if r == 0 else np.stack([r * np.cos(t), r * np.sin(t), np.full(sides, z)], 1)
    rows = [ring(z, r) for z, r in outer]
    back = [ring(z, r) for z, r in inner]
    skin = loft([back[-1]] + rows, caps=False)
    lining = loft(back, caps=False)
    m = join(skin, lining)
    m.merge_vertices()
    m.fix_normals()
    return put(mesh(m.vertices, m.faces), a, way)


def pivot(p):
    """Spindle, bearing and lever of one wiper, with the ball its links hang on."""
    p = np.asarray(p, float)
    base = p - SPINDLE * 22                                              # any longer and it would reach through the back of the structure group's water channel
    end = base + LEVER * 50
    m = join(turned([(-26, 0), (-26, 6), (-20, 6), (-20, 13), (-12, 13), (-10, 22), (-7, 22), (-7, 8), (14, 8), (14, 5), (30, 4.4), (30, 0)], p, SPINDLE, 24), hexagon(22, -7, 0, p, SPINDLE),
             strap([base - LEVER * 4, end + LEVER * 6], 18, 4, np.cross(SPINDLE, LEVER)), turned([(-14, 0), (-14, 6), (-9, 7.5), (-4, 6), (0, 5), (0, 0)], end, SPINDLE, 18))
    return m, end - SPINDLE * 9


def link(a, b):
    """A pressed link with a cup at either end."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    way = unit(b - a)
    side = unit(np.cross(way, SPINDLE))
    up = np.cross(side, way)
    bar = [a + way * 6, a + way * 34, b - way * 34, b - way * 6]
    rail = [strap([p + side * s for p in (bar[1], bar[2])], 9, 1.6, up) for s in (7.2, -7.2)]
    return join(strap(bar, 16, 2, side), *rail, *[turned([(-7, 0), (-7, 10), (5, 10), (5, 7), (7, 7), (7, 0)], p, up, 20) for p in (a, b)])


def tank():
    w = M.WASHER_TANK
    (x0, x1), (z0, z1), (y0, y1) = w["x"], w["z"], w["y"]
    ring = lambda grow, r, y, slope: _lie(rounded(x0 - grow, x1 + grow, z0 - grow, z1 + grow, r, 5), y, slope, z0, z1)
    drop, low = w["front_drop"], w["bottom_drop"]
    rings = [ring(-8, 10, y0, low), ring(-2, 12, y0 + 3, low), ring(0, 14, y0 + 10, low), ring(0, 14, y1 - 14, drop), ring(-3, 14, y1 - 5, drop), ring(-11, 12, y1, drop)]
    body = cq.Workplane(obj=cq.Solid.makeLoft([cq.Wire.makePolygon([cq.Vector(*map(float, p)) for p in r], close=True) for r in rings], True))
    za, zb, roof, deep = w["recess"]                                     # where the pump stands
    body = body.cut(cq.Workplane("XY").box(deep + 20, roof - y0 + 60, zb - za).translate((x1 - deep / 2 + 10, (roof + y0 - 60) / 2, (za + zb) / 2)))
    cx, cy, cz = w["cap"]
    neck = turned([(-14, 0), (-14, 17), (-3, 17), (-3, 0)], (cx, cy, cz), (0, 1, 0), 28)
    return join(solid(body), neck)


def _lie(outline, y, drop, z0, z1):
    return np.stack([outline[:, 0], y - drop * np.clip((outline[:, 1] - z0) / (z1 - z0), 0, 1), outline[:, 1]], 1)


def parts():
    body, gear, shaft = motor()
    yield Part("wiper-motor", "Wiper motor", "Motor de limpiaparabrisas", body, ZINC, "drawing", "Hidden under its cover, which gives place and size; form from the drawing", (.06, .44, .14), 4, [(50, "3"), (50, "4")])
    yield Part("wiper-motor-cover", "Cover of the wiper motor", "Protector de motor limpiaparabrisas", cover(), PLASTIC, "scan", "Barrel 114 mm across, from the scan", (.10, .54, .24), 3, [(50, "8"), (50, "9")])
    corners = np.array([(34, 868), (232, 868), (222, 764), (158, 702), (92, 702), (52, 772)], float)
    axes = frame((0, .34, -.94))                                         # its back looks at the cabin
    flat = lambda share, deep: np.array([(132, 785, 846) + axes @ np.array([-(x - 132) * share, (y - 785) * share, deep]) for x, y in corners])
    dish = loft([flat(.62, 11), flat(.80, 0), flat(1, 0), flat(1, -2), flat(.80, -2), flat(.62, 9)])
    yield Part("wiper-motor-bracket", "Bracket of the wiper motor", "Soporte de motor limpiaparabrisas",
               join(dish, *[bolt((x, y + 6, z), (0, -.34, -.94), 6, 14) for x, y, z in ((60, 846, 826), (208, 846, 826), (125, 716, 874))]),
               STEEL, "estimated", "Hidden behind the motor; outline and dish from the drawing", (.06, .40, .02), 6, [(50, "1"), (50, "2")])
    left, left_ball = pivot(M.WIPER_PIVOTS[0])
    right, right_ball = pivot(M.WIPER_PIVOTS[1])
    crank_root = np.array(M.WIPER_CRANK, float)
    crank_end = crank_root + unit(np.cross(shaft, (.3, 1, 0))) * -42
    yield Part("wiper-motor-crank", "Crank of the wiper motor", "Leva de motor limpiaparabrisas",
               join(strap([crank_root, crank_root * .6 + crank_end * .4 + shaft * 4, crank_end + shaft * 4], 16, 4, np.cross(shaft, crank_end - crank_root)), turned([(-6, 0), (-6, 9), (8, 9), (8, 0)], crank_root, shaft, 20),
                    turned([(2, 0), (2, 5), (12, 6.5), (18, 5), (18, 0)], crank_end, shaft, 16)), ZINC, "drawing", "Form from the drawing", (.06, .40, -.06), 5, [(50, "21")])
    yield Part("wiper-link-motor", "Wiper link, motor to driver's pivot", "Varillaje, eje a motor", link(crank_end + shaft * 12, left_ball - SPINDLE * 9), STEEL, "estimated", "Between the crank and the measured pivot", (.12, .38, -.12), 5, [(50, "12")])
    yield Part("wiper-link-pivots", "Wiper link between the two pivots", "Varillaje entre ejes", link(left_ball + SPINDLE * 1, right_ball + SPINDLE * 1), STEEL, "estimated", "Between the measured pivots", (0, .34, -.18), 5, [(50, "11")])
    yield Part("wiper-pivot-left", "Wiper pivot, driver's side", "Eje de mando izquierdo", left, ZINC, "scan", "Place triangulated by the body group", (.10, .42, -.14), 4, [(50, "14")], "wiper-pivot")
    yield Part("wiper-pivot-right", "Wiper pivot, passenger's side", "Eje de mando derecho", right, ZINC, "scan", "Place triangulated by the body group", (-.10, .42, -.14), 4, [(50, "13")], "wiper-pivot")

    w = M.WASHER_TANK
    x0, low = w["x"][0], w["y"][0] - w["bottom_drop"] - 3
    bracket = join(strap([(x0 - 3, low + 22, 1290), (x0 - 3, 786, 1290), (x0 - 50, 792, 1290)], 42, 2.5, (0, 0, 1)), strap([(x0 - 3, low + 22, 1290), (x0 - 1, low, 1290), (w["x"][1] - 44, low, 1290)], 42, 2.5, (0, 0, 1)),
                   bolt((x0 - 38, 794, 1290), (0, -1, 0), 6, 14))
    yield Part("washer-tank", "Washer tank with its bracket", "Depósito de lavaparabrisas con soporte", join(tank(), bracket), "yellowed plastic", "scan", "94 x 150 mm, scan; its bottom and the recess for the pump from two photos", (-.26, .24, .04), 4, [(53, "1"), (53, "3")])
    cap = [(-6, 0), (-6, 19), (-5, w["cap_r"]), (-1, w["cap_r"]), (0, w["cap_r"] - 1.4), (0, 0)]
    yield Part("washer-tank-cap", "Cap of the washer tank", "Tapa de depósito de lavaparabrisas", turned(cap, w["cap"], (0, 1, 0), 40), "yellowed plastic", "scan", "40 mm across; marked 74EG 17632 BE as in the catalogue", (-.28, .36, .04), 1, [(53, "2")])
    p, r, half, plug = (np.asarray(M.WASHER_PUMP[k], float) for k in ("at", "r", "half", "plug"))
    mouth = [box((plug[0] - 10, plug[0]), (plug[1] + a, plug[1] + b), (plug[2] - 10.8, plug[2] + 10.8), .5) for a, b in ((-6.8, -5.4), (5.4, 6.8))] + [box((plug[0] - 10, plug[0]), (plug[1] - 6.8, plug[1] + 6.8), (plug[2] + a, plug[2] + b), .5) for a, b in ((-10.8, -9.4), (9.4, 10.8))]
    yield Part("washer-pump", "Washer pump", "Bomba de lavaparabrisas",
               join(turned([(-half, 0), (-half, r - 3), (3 - half, r), (half - 2, r), (half, r - 2), (half, 0)], p, (0, 1, 0), 28), pipe([p + (-8, 8 - half, 0), p + (-r - 9, 8 - half, 0)], 9, 12), pipe([p + (0, 2 - half, 0), p + (0, -half - 9, 0)], 6, 10),
                    box((p[0] - 9, plug[0] - 9), (p[1] + half - 1, plug[1] + 7), (plug[2] - 11, plug[2] + 11), 1.5), *mouth), PLASTIC, "scan", "Barrel and plug seen in two photos, 2 mm; its lower end and its pipes estimated", (-.18, .10, .02), 3, [(53, "12"), (53, "6")])
    jets = [np.asarray(j, float) for j in M.WASHER_JETS]
    tee = np.asarray(M.WASHER_HOSE[-1], float)
    branches = [pipe(flow([tee, (tee + j) / 2 + (0, 4, -2), j - (0, 22, 0), j - (0, 10, 0)], 10), 5.5, 8, open_ends=(False, False)) for j in jets]
    yield Part("washer-hose", "Washer hose with tee", "Manguera de lavaparabrisas con conexión T", join(pipe(flow(M.WASHER_HOSE, 12, 150), 6.5, 10), *branches, turned([(-14, 0), (-14, 5), (14, 5), (14, 0)], tee, (1, 0, 0), 12)), RUBBER, "estimated",
               "A coil of it lies on the inner wing in 161545; the way to the jets is hidden", (-.06, .30, -.06), 3, [(53, "4"), (53, "9")])
    jet = join(turned([(-12, 0), (-12, 3), (0, 3), (0, 9), (3, 9), (7, 5), (8, 0)], (0, 0, 0), (0, 1, 0), 20), box((-3.5, 3.5), (2, 9), (-9, 0), 1))
    for side, name, es, j in ((1, "left", "izquierda", jets[1]), (-1, "right", "derecha", jets[0])):
        yield Part(f"washer-jet-{name}", f"Washer jet, {name}", f"Boquilla de lavaparabrisas {es}", jet, PLASTIC, "estimated", "In no photo; place on the cowl from the drawing", (.06 * side, .46, -.06), 1, [(53, "10")], "washer-jet", "washer-jet", at(j))
