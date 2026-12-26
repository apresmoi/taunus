"""Distributor with cap, rotor and electronic pick-up, leads, coil."""
import numpy as np

import measurements as M
from part import Part
from shapes import box, cone, cut, group, hex_bolt, hull, join, polygon, prism, put, rod, round_off, tube, turned

# The distributor's own frame: z along its shaft, z = 0 in the middle of the coil tower's foot, x towards the driver's side.
D = M.DISTRIBUTOR
top, axis = np.array(D["top"], float), np.array(D["axis"], float) / np.linalg.norm(D["axis"])
FRAME = (tuple(top - 25 * axis), tuple(axis), (1, 0, 0))
_x = np.array([1.0, 0, 0]) - axis[0] * axis
_x /= np.linalg.norm(_x)
_base = np.stack([_x, np.cross(axis, _x), axis])
local = lambda p: _base @ (np.asarray(p, float) - FRAME[0])
R, H = D["cap_r"], D["cap_high"]
TOWERS = {k: local(b)[:2] / np.linalg.norm(local(b)[:2]) * D["tower_r"] for k, (b, _) in M.CAP_BOOTS.items()}


def cap():
    deck = 0.0                                                   # top of the cap's roof
    shell = turned([(0, deck), (R - 7, deck), (R - 2, deck - 3), (R, deck - 8), (R, deck - H + 7), (R + 3, deck - H + 6), (R + 3, deck - H), (R - 2, deck - H), (R - 3, deck - 8), (R - 9, deck - 4), (0, deck - 4)])
    towers = [cone(9.5, 8.2, (x, y, deck - 5), (x, y, deck + 17)) for x, y in TOWERS.values()]
    middle = turned([(0, deck - 3), (16, deck - 3), (15, deck + 7), (9, deck + 16), (8, deck + 25), (0, deck + 25)])
    lugs = [box(R - 3, R + 7, -9, 9, deck - H, deck - H + 15).rotate((0, 0, 0), (0, 0, 1), a) for a in (100, 280)]
    bores = [rod(4, (x, y, deck + 5), (x, y, deck + 18)) for x, y in TOWERS.values()] + [rod(4, (0, 0, deck + 12), (0, 0, deck + 26))]
    return cut(join(shell, towers, middle, lugs), *bores)


def rotor():
    z = -H + 14
    body = join(rod(11, (0, 0, z - 8), (0, 0, z + 14)), prism(hull([(0, 0, 11), (13, 0, 7)]), z + 6, z + 14))
    x, y = TOWERS[1]
    arm = join(box(0, 21.5, -3.2, 3.2, z + 14, z + 15.6), box(-14, 0, -2, 2, z + 14, z + 15.2))
    spin = np.degrees(np.arctan2(y, x))
    turn = lambda s: s.rotate((0, 0, 0), (0, 0, 1), spin)
    return [turn(cut(body, rod(6.3, (0, 0, z - 9), (0, 0, z + 6)))), turn(arm)]


def housing():
    z0, r = -H, D["body_r"]
    bowl = turned([(12, z0 - 34), (24, z0 - 34), (r - 2, z0 - 22), (r, z0 - 18), (r, z0), (r - 3, z0), (r - 3, z0 - 17), (r - 6, z0 - 20), (12, z0 - 24)])
    neck = turned([(7, SEAT - 26), (13.4, SEAT - 26), (13.4, SEAT + 6.5), (19, SEAT + 6.5), (22, z0 - 33), (7, z0 - 33)])
    x, y = local(M.MODULE_PLUG["foot"])[:2]
    a, far = np.degrees(np.arctan2(y, x)), np.hypot(x, y)
    plug = round_off(prism(hull([(r - 6, 0, 12), (far, 0, 13)]), z0 - 17, z0 - 1), 2)         # carries the socket beside the cap
    vac = box(r - 6, r + 6, -11, 11, z0 - 18, z0 - 6).rotate((0, 0, 0), (0, 0, 1), VACUUM_TURN)
    return join(bowl, neck, plug.rotate((0, 0, 0), (0, 0, 1), a), vac)


SEAT = 25 - D["seat"]                                           # where the housing sits on the block
VACUUM_TURN = -8.6                                              # towards the end of its hose, see M.VACUUM_HOSE


def pickup():
    """Electronic pick-up and its module, under the rotor."""
    z = -H - 14
    plate = cut(rod(30, (0, 0, z), (0, 0, z + 2)), rod(12, (0, 0, z - 1), (0, 0, z + 3)))
    reluctor = join(prism([(q * np.cos(a), q * np.sin(a)) for k in range(4) for a, q in ((np.pi / 2 * k - .12, 16), (np.pi / 2 * k + .12, 16), (np.pi / 2 * k + .35, 11.5), (np.pi / 2 * k + 1.22, 11.5))], z + 6, z + 13))
    coil = join(box(17, 28, -8, 8, z + 2, z + 14))
    module = round_off(box(-29, -13, -14, 14, z + 2, z + 11), 1.5)
    spin = np.degrees(np.arctan2(*local(M.MODULE_PLUG["foot"])[1::-1]))
    turn = lambda s: s.rotate((0, 0, 0), (0, 0, 1), spin)
    return [turn(plate), cut(reluctor, rod(6.2, (0, 0, z + 5), (0, 0, z + 14))), turn(coil), turn(module)]


def shaft():
    """From the housing's foot to the rotor. The gear below it is `distributor-gear` in the engine model."""
    return [join(rod(6, (0, 0, SEAT), (0, 0, -H + 11)), rod(9, (0, 0, -H - 22), (0, 0, -H - 18)))]


def vacuum_unit():
    z, r = -H - 12, D["body_r"]
    can = turned([(0, 0), (13, 0), (26, 7), (28, 9), (28, 12), (26, 14), (12, 21), (6, 22), (0, 22)])
    pipe_ = rod(3, (0, 0, 21), (0, 0, 35))
    body = put(join(can, pipe_), (r + 5, 0, z), (1, 0, 0), (0, 0, 1))
    arm = join(box(14, r + 6, -4, 4, z + 5, z + 6.5), box(r - 1, r + 6, -14, 14, z - 8, z + 8))
    return [s.rotate((0, 0, 0), (0, 0, 1), VACUUM_TURN) for s in (body, arm)]


def clamp():
    z = SEAT + 6
    plate = cut(prism(hull([(0, 0, 22), (32, 0, 11)]), z - 6, z), rod(13.6, (0, 0, z - 7), (0, 0, z + 1)), box(8, 26, -4.5, 4.5, z - 7, z + 1))
    spin = -40
    return [s.rotate((0, 0, 0), (0, 0, 1), spin) for s in (plate, put(hex_bolt(8, 24, 13), (32, 0, z)))]


def clips():
    out = []
    for a in (100, 280):
        strap = tube([(R + 2, 0, -H - 14), (R + 8, 0, -H - 4), (R + 9, 0, -H + 8), (R + 5, 0, -H + 17), (R + 1, 0, -H + 15)], 1.6, sides=6)
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        out += [strap.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), np.array([0, y * 5, 0]) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])) for y in (-1, 0, 1)]
    return out


# --- Leads ----------------------------------------------------------------------------------------------------------------
_plug = np.array([-np.sin(np.radians(M.PLUG_ANGLE)), np.cos(np.radians(M.PLUG_ANGLE)), 0])


def lead(k):
    foot = np.array([*M.PLUG_FOOT, M.PLUG_Z[k - 1]])
    at = lambda s: M.to_car([foot + s * _plug])[0]
    boot = tube([at(q) for q in (52, 66, 80, 100, 113, 122, 128)], [(0, 8.5), (.35, 9.5), (.7, 11.5), (.74, 14.5), (.9, 14.5), (.96, 11), (1, 6)], sides=14)
    bulb, end = (M.to_car([p])[0] for p in M.CAP_BOOTS[k])
    along = (end - bulb) / np.linalg.norm(end - bulb)
    x, y = TOWERS[k]
    foot2 = M.to_car([np.array([x, y, 8.0]) @ _base + FRAME[0]])[0]
    tip = M.to_car([np.array([x, y, 23.0]) @ _base + FRAME[0]])[0]
    cap_boot = tube([foot2, tip, (tip + end) / 2, end - 6 * along, end + 5 * along], [(0, 11.6), (.42, 12), (.62, 9.4), (.86, 7.4), (.9, 8.2), (1, 7.6)], sides=14)
    path = [at(124), at(131), *M.LEADS[k][1:-1], end]
    return [tube(path, M.LEAD_R, sides=10, bend=8), boot, cap_boot]


def lead_comb():
    """Black comb that holds the four leads apart where they leave the air filter."""
    p = [np.array(q, float) for q in M.LEAD_COMB]
    paths = [np.array(M.LEADS[k], float) for k in (1, 2, 3, 4)]
    out = []
    for q, path in zip(p, paths):
        i = int(np.argmin(np.linalg.norm(path - q, axis=1)))
        d = path[min(i + 1, len(path) - 1)] - path[i - 1]
        out.append(put(cut(rod(M.LEAD_R + 2.4, (0, 0, -3), (0, 0, 3)), rod(M.LEAD_R + .1, (0, 0, -4), (0, 0, 4))), q, tuple(d)))
    low = np.array([0, -M.LEAD_R - 2, 0])
    return group(out + [rod(1.7, tuple(a + low), tuple(b + low)) for a, b in zip(p, p[1:])])


def coil_lead():
    tip = lambda s: M.to_car([np.array([0, 0, s]) @ _base + FRAME[0]])[0]
    boot = tube([tip(9), tip(24), tip(40), tip(62)], [(0, 11), (.3, 11.5), (.34, 10), (.8, 8.4), (.86, 9), (1, 6)], sides=14)
    a, u = np.array(M.COIL["at"]), np.array(M.COIL["axis"])
    u = u / np.linalg.norm(u)
    end = tube([a - 14 * u, a - 28 * u, a - 44 * u], [(0, 12), (.4, 12), (.5, 8.5), (1, 6.5)], sides=14)
    return [tube([tip(58), *M.COIL_LEAD[1:-1], a - 42 * u], M.COIL_LEAD_R, sides=10, bend=8), boot, end]


def vacuum_hose():
    """From the carburettor's base to the vacuum unit, with a rubber elbow at the upper end."""
    turn = np.radians(VACUUM_TURN)
    pipe_ = lambda s: M.to_car([np.array([s * np.cos(turn), s * np.sin(turn), -H - 12]) @ _base + FRAME[0]])[0]
    a, b, c = (np.array(p, float) for p in M.VACUUM_HOSE[:3])
    elbow = tube([a - (3, 1, 1), a + (b - a) * .5, b, b + (c - b) * .25], [(0, 4.8), (.7, 4.8), (1, 4.2)], sides=12)
    return [tube([*M.VACUUM_HOSE, pipe_(98), pipe_(84), pipe_(68)], M.VACUUM_HOSE_R, sides=10, bend=8), elbow]


# --- Coil ------------------------------------------------------------------------------------------------------------------
def coil():
    r, n = M.COIL["r"], M.COIL["long"]
    can = turned([(0, 0), (r - 3, 0), (r, 3), (r, n - 4), (r - 4, n), (0, n)])
    return put(can, M.COIL["at"], M.COIL["axis"], (0, 1, 0))


def coil_top():
    head = turned([(0, 1), (24, 1), (24, -5), (15, -8), (11.5, -14), (11.5, -27), (4.5, -27), (4.5, -12), (0, -12)])
    studs = [join(rod(2.4, (0, s * 17, -3), (0, s * 17, -16)), put(prism(polygon(6, 8), 0, 4), (0, s * 17, -9))) for s in (-1, 1)]
    return [put(head, M.COIL["at"], M.COIL["axis"], (0, 1, 0)), put(group(studs), M.COIL["at"], M.COIL["axis"], (0, 1, 0))]


def coil_bracket():
    """A band whose two ends, pressed together, reach forwards and down to the shelf."""
    r, x0, F = M.COIL["r"], M.COIL["at"][0], M.COIL_FOOT
    z0, z1 = (b - x0 for b in M.COIL_BAND)
    (f0, f1), (sx, sr), (bx, br) = (q - x0 for q in F["x"]), F["screw"], F["bolt"]
    foot = box(r - 1, 67, -2, 2, f0, f1)
    fixings = [join(rod(4.2, (sr, 2, sx - x0), (sr, 4.6, sx - x0)), rod(2.6, (sr, -6, sx - x0), (sr, 3, sx - x0))), put(hex_bolt(6, 14, 10), (br, 2, bx - x0), (0, 1, 0))]
    turn = lambda s: s.rotate((0, 0, 0), (0, 0, 1), 136)
    band = cut(join(rod(r + 1.6, (0, 0, z0), (0, 0, z1)), turn(foot)), rod(r, (0, 0, z0 - 15), (0, 0, z1 + 9)))
    return [put(s, M.COIL["at"], M.COIL["axis"], (0, 1, 0)) for s in (band, *(turn(f) for f in fixings))]


def module_cable():
    """Red and black wires in a black sheath, from the plug that stands beside the distributor's cap to the coil."""
    x, y, z = M.COIL["at"]
    path = np.array(M.MODULE_CABLE, float)
    ends = [tube([(x - 9, y, z + 17), (x - 7, y - 8, z + 26), (x + 4, y - 4, z + 30), path[0]], 1.6, sides=6), tube([(x - 9, y, z - 17), (x - 4, y + 14, z - 18), (x + 5, y + 29, z - 4), (x + 13, y + 22, z + 20), path[0]], 1.6, sides=6)]
    foot, seam, mouth = M.to_car([M.MODULE_PLUG[k] for k in ("foot", "seam", "mouth")])
    up = (mouth - foot) / np.linalg.norm(mouth - foot)
    low, top = (seam - foot) @ up, (mouth - foot) @ up
    (r1, r0), body = M.MODULE_PLUG["boot"], M.MODULE_PLUG["body"]
    plug = turned([(0, -3), (body, -3), (body, low - 1), (body - .8, low), (r0, low), (r0 - .3, low + 9), (r0 - 1.1, low + 10), (r1, top - 2), (r1 + .4, top - 1), (r1 + .2, top), (4.4, top), (4.2, top - 5), (0, top - 5)])
    side = np.cross(up, mouth - path[-1])
    side /= np.linalg.norm(side)
    wires = [tube([path[-1] - (path[-1] - path[-2]) * .3 + side * k, path[-1] + side * k, (path[-1] + mouth) / 2 + up * 4 + side * k, mouth + up * 1.5 + side * k, mouth - up * 6 + side * k], 1.5, sides=6) for k in (-1.7, 1.7)]
    return [tube(path, 3.25, sides=8, bend=10), put(plug, foot, up), *wires, *ends]


PARTS = [
    Part("distributor-cap", "Distributor cap", "Tapa de distribuidor", cap, "black plastic", "scan", "axis and towers measured in four photos, 3 mm off; shape from shop photo GEN4040", (160, 300, 60), 3, [(293, "10")], place=FRAME),
    Part("distributor-rotor", "Distributor rotor", "Rotor de distribuidor", rotor, "brown plastic", "drawing", "drawing and shop photo GEN107, fitted to the cap", (160, 230, 60), 4, [(293, "18")], place=FRAME),
    Part("distributor-housing", "Distributor housing", "Cuerpo de distribuidor", housing, "cast aluminium", "drawing", "axis measured; drawing scaled by the cap", (160, 60, 60), 8, [(293, "1")], place=FRAME),
    Part("distributor-pickup", "Electronic pick-up module inside the distributor", "Módulo captor de encendido electrónico", pickup, "dark steel", "estimated", "not visible: the plug and its red and black wires show that it is there, in place of the points", (160, 160, 60), 5, [(293, "19"), (293, "20")], place=FRAME),
    Part("distributor-shaft", "Distributor shaft", "Eje de distribuidor", shaft, "steel", "drawing", "drawing; its gear is part of the engine model", (160, -60, 60), 9, [(293, "6")], place=FRAME),
    Part("distributor-vacuum-unit", "Vacuum advance unit", "Avance por vacío de distribuidor", vacuum_unit, "zinc-plated steel", "drawing", "drawing; its direction follows from its hose, the unit itself is hidden", (260, 90, 60), 6, [(293, "16")], place=FRAME),
    Part("distributor-clamp", "Distributor clamp, bolt and cap clips", "Abrazadera y grapas de distribuidor", lambda: [*clamp(), *clips()], "steel", "drawing", "drawing", (230, 20, 60), 7, [(293, "2"), (293, "3"), (293, "14")], place=FRAME),
    *[Part(f"spark-plug-lead-{k}", f"Spark plug lead, cylinder {k}", f"Cable de bujía, cilindro {k}", (lambda k=k: lead(k)), "orange silicone", "scan",
           "measured along its whole length in seven to fourteen photos, 1 mm off, at worst 2.6 mm; where it crosses another lead moved up to 3.6 mm away from it", (-60, 330 + 25 * k, 0), 2, [(296, str(3 + k))], "car", id="spark-plug-lead") for k in (1, 2, 3, 4)],
    Part("spark-plug-lead-comb", "Comb of the spark plug leads", "Separador de cables de bujía", lead_comb, "black plastic", "scan", "seen in photos 151105 and 161553", (-60, 470, 0), 1, [(296, "9")], "car"),
    Part("coil-lead", "Lead from coil to distributor", "Cable de bobina a distribuidor", coil_lead, "rubber", "scan", "measured along its whole length in sixteen photos, 1 to 3 mm off; lifted up to 7 mm where it crosses the throttle cable", (120, 360, -120), 2, [(296, "8")], "car"),
    Part("distributor-vacuum-hose", "Vacuum hose from carburettor to distributor", "Manguera de avance por vacío", vacuum_hose, "rubber", "scan", "measured in eight photos, 1 to 2 mm off; its last 5 cm hidden", (300, 150, 60), 4, [], "car"),
    Part("ignition-coil", "Ignition coil", "Bobina de encendido", coil, "aluminium", "scan", "cylinder fitted to the scan, 1 mm off; a silver can with the rest of a red label", (60, 320, -200), 5, [(296, "1")], "car"),
    Part("ignition-coil-top", "Coil top with terminals", "Tapa y bornes de bobina", coil_top, "black plastic", "scan", "place from the scan, shape from shop photo BO0084", (-30, 320, -200), 4, [(296, "1")], "car"),
    Part("ignition-coil-bracket", "Coil bracket", "Abrazadera de bobina", coil_bracket, "black painted steel", "scan", "band, foot and screws measured in photo 161758, 1 mm off", (60, 400, -200), 4, [(296, "2")], "car"),
    Part("ignition-module-cable", "Module cable from distributor to coil", "Cable de módulo a bobina", module_cable, "rubber", "scan", "measured along its length in five photos, 0.4 mm off at the plug, 1 to 2 mm behind, there moved up to 9 mm away from the brake servo; 10 cm beside that hidden. Its plug beside the distributor measured in four, 1 mm; the plug's foot is hidden", (200, 330, -120), 3, [], "car"),
]
