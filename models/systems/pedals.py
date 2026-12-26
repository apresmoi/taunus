"""Brake, clutch and accelerator pedals with their bracket, springs and the brake light switch."""
import numpy as np

import measurements as M
from brakes import on_servo
from part import Part
from shapes import band, bends, bolt, box, flow, hexagon, join, mesh, pipe, put, rounded, slab, strap, turned, unit

STEEL, RUBBER, ZINC = "painted steel", "rubber", "zinc plated steel"
Y, Z = M.PEDAL_PIVOT
X = np.array([1.0, 0, 0])
FACE = unit((0, .40, -.92))                  # the pads look back and up at the foot
UP = unit((0, .92, .40))
CHEEKS = (300.0, 442.0)                      # x of the bracket's two sides
BRAKE_X, CLUTCH_X = 350.0, 412.0             # x of the pedals' hubs on the shaft


def plate_yz(outline, x0, x1, holes=()):
    """A plate across the car from an outline (z, y)."""
    return slab([(-z, y) for z, y in outline], 0, x1 - x0, (x0, 0, 0), (1, 0, 0), (0, 1, 0), [(-z, y, r) for z, y, r in holes])


def pad(middle, size, ribs=6):
    w, h = size
    parts = [slab(rounded(-w / 2, w / 2, -h / 2, h / 2, 8), 0, 8, (0, 0, 0), edge=1.6)]
    for k in range(ribs):
        y = h * (-.36 + .72 * k / (ribs - 1))
        parts.append(box((-w * .38, w * .38), (y - 1.7, y + 1.7), (7, 10)))
    return put(join(*parts), np.asarray(middle, float) - FACE * 8, FACE, UP)


def arm(hub_x, middle):
    """The pressed lever from the shaft down to its pad."""
    x, y, z = middle
    path = bends([(hub_x, Y + 6, Z + 1), (hub_x, Y - 70, Z - 14), (x + (hub_x - x) * .3, y + 78, z + 52), (x, y - 12, z + 4)], [60, 90], 6)
    foot = strap([np.asarray(middle, float) - FACE * 9.5 + UP * s for s in (24, -24)], 34, 3, X)
    return join(strap(path, 25, 7, X), turned([(-17, 0), (-17, 13), (17, 13), (17, 0)], (hub_x, Y, Z), X, 28), foot)


def coil(a, b, across, wire, turns):
    a, b = np.asarray(a, float), np.asarray(b, float)
    way = unit(b - a)
    side = unit(np.cross(way, (0.3, 1, .2)))
    up = np.cross(way, side)
    t = np.linspace(0, 1, int(turns * 14))
    s = 8 + t * (np.linalg.norm(b - a) - 16)
    ring = across / 2 * (np.cos(2 * np.pi * turns * t)[:, None] * side + np.sin(2 * np.pi * turns * t)[:, None] * up)
    return pipe(np.vstack([a, a + way * s[:, None] + ring, b]), wire, 6, open_ends=(False, False))


def parts():
    rear, mid = 676, (CHEEKS[0] + CHEEKS[1]) / 2                          # it reaches back to the flange of the dashboard's crossmember, y 749.5 in ../structure, below the speedometer cable of ../inside
    wall = 998.5                                                         # middle of its flange, on the cabin side of the bulkhead
    cheek = [(wall - .5, 632), (wall - .5, 777), (852, 778), (rear + 26, 769), (rear, 752), (rear, 749.8), (rear + 14, 749.8), (838, 742), (850, 704), (872, 664), (908, 640)]          # its top stays under the bulkhead's shelf
    bracket = join(plate_yz(cheek, CHEEKS[0], CHEEKS[0] + 2.5, [(Z, Y, 8.2)]), plate_yz(cheek, CHEEKS[1] - 2.5, CHEEKS[1], [(Z, Y, 8.2)]),
                   strap([(mid, 776, wall - .5), (mid, 777, 852), (mid, 768, rear + 26), (mid, 752, rear + 3), (mid, 751, rear - 2)], CHEEKS[1] - CHEEKS[0], 2.5, X),
                   *[bolt((x, 752.5, rear + 1), (0, -1, 0), 6, 12) for x in (CHEEKS[0] + 22, CHEEKS[1] - 22)],
                   *[strap([(x + s * 1, 700, wall), (x + s * 26, 700, wall)], 130, 3, (0, 1, 0)) for x, s in ((CHEEKS[0], 1), (CHEEKS[1], -1))],
                   *[bolt((x, y, wall - 1.5), (0, 0, 1), 8, 18) for x in (CHEEKS[0] + 14, CHEEKS[1] - 14) for y in (652, 748)],
                   strap([(BRAKE_X - 22, 789, 838), (BRAKE_X - 22, 676, 832), (BRAKE_X - 22, 652, 830)], 24, 2.5, X))
    yield Part("pedal-bracket", "Pedal bracket", "Soporte de pedales", bracket, STEEL, "estimated", "Hidden under the dashboard; form from the drawing, place from the pedals and the servo", (.10, .16, .16), 6, [(143, "1")])
    yield Part("pedal-shaft", "Pedal shaft with bushes", "Eje de pedales con bujes",
               join(turned([(-6, 0), (-6, 7.9), (148, 7.9), (148, 0)], (CHEEKS[0], Y, Z), X, 24), *[band(8, 12.8, a, b, (0, Y, Z), X, 24) for a, b in ((328, 332.5), (367.5, 372), (390, 394.5), (429.5, 434))],
                    *[band(8, 12, a, a + 1.6, (0, Y, Z), X, 20) for a in (296, 444)]), "steel", "drawing", "Form from the drawing", (.40, .10, .10), 4, [(143, "10"), (143, "13"), (143, "11"), (143, "12")])

    eye = np.array([BRAKE_X + 22.0, Y - 64.2, Z + 19.2])
    yield Part("brake-pedal", "Brake pedal", "Pedal de freno",
               join(arm(BRAKE_X, M.BRAKE_PAD), strap([(BRAKE_X, Y - 20, Z + 6), (BRAKE_X, eye[1] - 12, eye[2] + 4)], 26, 8, X), turned([(-26, 0), (-26, 5), (12, 5), (12, 0)], eye, X, 16)), STEEL, "manual",
               "296 mm from pivot to foot and 67 mm to the push rod, manual p. 334; pad from three photos", (.04, .02, -.14), 5, [(143, "16"), (143, "21")])
    yield Part("brake-pedal-pad", "Brake pedal rubber", "Goma de pedal de freno", pad(M.BRAKE_PAD, M.PEDAL_PAD), RUBBER, "scan", "Three photos, 5 mm across and 15 mm in depth", (.02, -.02, -.34), 1, [(143, "18")], "pedal-pad")
    yield Part("clutch-pedal", "Clutch pedal", "Pedal de embrague",
               join(arm(CLUTCH_X, M.CLUTCH_PAD), strap([(CLUTCH_X, Y + 4, Z), (CLUTCH_X, Y + 62, Z + 30)], 22, 7, X), turned([(-14, 0), (-14, 4), (14, 4), (14, 0)], (CLUTCH_X, Y + 56, Z + 27), X, 14)), STEEL, "scan",
               "Pad from three photos, the rest as the brake pedal", (.14, .02, -.14), 5, [(143, "15"), (143, "30")])
    yield Part("clutch-pedal-pad", "Clutch pedal rubber", "Goma de pedal de embrague", pad(M.CLUTCH_PAD, M.PEDAL_PAD), RUBBER, "scan", "Three photos, 5 mm across and 15 mm in depth", (.16, -.02, -.34), 1, [(143, "17")], "pedal-pad")

    rod = [on_servo(0, 0, -92), on_servo(0, 0, -112), eye]
    yield Part("brake-servo-pushrod", "Push rod from brake pedal to servo", "Varilla de empuje de servofreno",
               join(pipe(rod, 9, 14, open_ends=(False, False)), band(5.2, 11, -5, 5, eye, X, 24)), ZINC, "estimated", "Between the servo's axis and the pedal's eye", (.12, .14, .06), 5, [(150, "8")])
    at = np.array([BRAKE_X - 22, 664.0, 830.0])
    way = unit((0, .10, .995))
    yield Part("brake-light-switch", "Brake light switch", "Interruptor de luz de freno",
               join(turned([(-26, 0), (-26, 12), (-8, 12), (-8, 9), (-6, 7), (20, 7), (20, 3), (30, 3), (30, 0)], at, way, 24), hexagon(17, 4, 9, at, way), *[put(box((x - .5, x + .5), (-3.5, 3.5), (-38, -26)), at, way) for x in (-5, 5)]),
               "white plastic", "drawing", "Form from the drawing; place on its tab estimated", (.02, .10, -.26), 2, [(143, "8"), (143, "9")])
    yield Part("brake-pedal-spring", "Return spring of the brake pedal", "Resorte de retorno de pedal de freno", coil((BRAKE_X + 6, Y - 96, Z - 24), (BRAKE_X + 40, 764, 948), 10, 1.8, 16), "spring steel", "drawing", "Place estimated",
               (.08, .14, .04), 3, [(143, "24")])
    yield Part("clutch-pedal-spring", "Assist spring of the clutch pedal", "Resorte de retorno de embrague", coil((CLUTCH_X + 14, Y + 30, Z + 14), (CLUTCH_X + 16, 768, 966), 26, 3.4, 8), "spring steel", "drawing", "Place estimated",
               (.20, .14, .04), 3, [(143, "7")])

    a = M.ACCELERATOR
    top, foot = np.asarray(a["top"], float), np.asarray(a["foot"], float)
    up = unit(top - foot)
    face = unit(np.cross(np.cross(up, (0, 0, -1)), up))
    long = np.linalg.norm(top - foot)
    w = a["width"]
    plate = join(slab(rounded(-w / 2, w / 2, 0, long, 7), 0, 9, edge=1.6), *[box((-w * .38, w * .38), (y - 1.6, y + 1.6), (8, 11)) for y in np.linspace(10, long - 10, 10)])
    back = (top * .55 + foot * .45) - face * 9
    yield Part("accelerator-pedal", "Accelerator pedal", "Pedal de acelerador", join(put(plate, foot - face * 9, face, up), put(box((-9, 9), (-10, 10), (-10, 0), 2), back, face, up)), "black plastic", "scan",
               "Two photos from nearly the same place: 5 mm across, 25 mm in depth", (-.06, -.02, -.30), 1, [(139, "8")])
    p = np.asarray(M.ACCELERATOR_PIVOT, float)
    lever = flow([p + (0, 30, -15), p, p + (-3, -90, -30), back + (12, 70, 70), back + (4, 14, 14), back], 9)
    yield Part("accelerator-lever", "Accelerator lever with its bracket", "Palanca de acelerador con soporte",
               join(pipe(lever, 9, 14, open_ends=(False, False)), turned([(-15, 0), (-15, 6), (27, 6), (27, 0)], p, X, 18), *[strap([p + (x, 0, 0), p + (x, 4, 24), p + (x, -18, 24)], 20, 2.5, X) for x in (-11, 23)],
                    strap([p + (4, 6, 25), p + (4, -58, 25)], 36, 2.5, X), *[bolt(p + (4, y, 23), (0, 0, 1), 8, 16) for y in (-14, -46)]), STEEL, "estimated", "Hidden behind the console; form from the drawing", (-.10, .06, -.10), 3,
               [(139, "5"), (139, "1"), (139, "6")])
    c = np.asarray(M.THROTTLE_CABLE, float)
    out = unit(c[-1] - c[-2])
    yield Part("accelerator-cable", "Accelerator cable, cabin end", "Cable de acelerador, extremo interior",
               join(pipe(flow(c, 9), 5.5, 10, open_ends=(False, False)), turned([(-23, 0), (-23, 5), (-9, 6), (-9, 10), (-3, 10), (-3, 7), (0, 7), (0, 0)], c[-1], out, 20), hexagon(10, -4, 4, c[0], X)), RUBBER, "estimated",
               "Hidden behind the dashboard; it leaves the bulkhead where the accessories group measured its engine side in three photos", (-.10, .16, .06), 4, [(141, "1")])
