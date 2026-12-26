"""Air conditioning in the engine bay: compressor with clutch and bracket, hoses, receiver-drier, condenser."""
import numpy as np

import measurements as M
from belts import groove
from part import Part
from shapes import bevel, box, cut, group, hex_bolt, hex_head, hull, join, polygon, prism, put, rod, round_off, socket_bolt, tube, turned

K = M.COMPRESSOR
cx, cy = M.COMPRESSOR_PULLEY["at"]
UP, SIDE = (0, 1, 0), (1, 0, 0)


def compressor():
    """Two half cylinders and two heads, with four lugs and the port blocks on top."""
    z0, z1 = K["z"]
    r = K["body_r"]
    halves = [rod(r, (cx, cy, z0 + 34), (cx, cy, K["seam"] - .6)), rod(r, (cx, cy, K["seam"] + .6), (cx, cy, z1 - 26)), rod(r - 2, (cx, cy, z0 + 30), (cx, cy, z1 - 24))]
    rear = put(turned([(0, 0), (r - 17, 0), (r - 10, 3), (r - 5, 9), (r - 2, 17), (r - 1, 32), (0, 32)]), (cx, cy, z0))
    front = put(turned([(0, 0), (r - 1, 0), (r - 1, 14), (r - 12, 20), (24, 22), (22, 26), (0, 26)]), (cx, cy, z1 - 26))
    ribs = [box(cx + (r - 3) * np.cos(a) - 4, cx + (r - 3) * np.cos(a) + 4, cy + (r - 3) * np.sin(a) - 4, cy + (r - 3) * np.sin(a) + 4, z0 + 36, z1 - 30) for a in np.radians((20, 62, 118, 160, 205, 335))]
    lugs = []
    for x, y, z in K["lugs"]:
        s = np.sign(x - cx)
        lugs.append(prism(hull([(x - s * 4, y - 2, 11), (cx + s * 30, y - 26, 12), (cx + s * 24, y - 44, 10)]), z - K["lug_wide"] / 2, z + K["lug_wide"] / 2))
    for s in (-1, 1):
        for z in (183.6, 281.0):
            lugs.append(prism(hull([(cx + s * 40, cy - 58, 11), (cx + s * 24, cy - 36, 14)]), z - 9, z + 9))
    holes = [rod(4.8, (x - np.sign(x - cx) * 4, y - 2, z - 20), (x - np.sign(x - cx) * 4, y - 2, z + 20)) for x, y, z in K["lugs"]]
    holes += [rod(5.2, (cx + s * 40, cy - 58, 160), (cx + s * 40, cy - 58, 310)) for s in (-1, 1)]
    return cut(join(halves, rear, front, ribs, lugs), *holes)


def compressor_bolts():
    out = [put(hex_bolt(8, 20, 12), (cx + 49 * np.cos(a), cy + 49 * np.sin(a), z), d) for a in np.radians(np.arange(30, 390, 60)) for z, d in ((K["z"][0] + 2, (0, 0, -1)), (K["z"][1] - 14, (0, 0, 1)))]
    return group(out + [put(socket_bolt(6, 12), p, UP) for p in K["screws"]])


def port_blocks():
    out = []
    for name, s in (("suction", 1), ("discharge", -1)):
        b = K[name]
        (z0, z1), x, y, r = b["z"], b["x"], b["y"], b["r"]
        thread = [cut(rod(r - .5, (x, y, z0 + 1 + 2.6 * i), (x, y, z0 + 2.4 + 2.6 * i)), rod(4, (x, y, 0), (x, y, 400))) for i in range(5)]
        pad = box(min(x, x - s * 26), max(x, x - s * 26), y - 22, y + 8 if name == "suction" else y - 10, 205, 259)
        if name == "suction":
            foot = rod(13, (x - s * 3, y - 40, 232), (x - s * 3, y, 232))
        else:                                                    # two necks that lead down along the body, and the seat of the switch
            down = np.array([cx - x, cy - y, 0]) / np.hypot(cx - x, cy - y)
            at = lambda z, q: np.array([x, y, z]) + down * q
            foot = join([rod(b["neck_r"], at(z, 0), at(z, 46)) for z in b["necks"]], [rod(b["neck_r"] + .9, at(z, 3), at(z, 8)) for z in b["necks"]], rod(9.5, (x, y, z1 - 8), K["switch"]["at"]))
        out.append(join(cut(join(rod(r - 1.6, (x, y, z0), (x, y, z1)), rod(r, (x, y, z0 + 15), (x, y, z1))), rod(6, (x, y, z0 - 1), (x, y, z0 + 30))), thread, round_off(pad, 3), foot))
    b = K["suction"]
    out.append(rod(6, (b["x"] + 3, b["y"], b["z"][1] - 2), (b["x"] + 5, b["y"], b["z"][1] + 14)))
    return out


def pressure_switch():
    """Hexagon, crimped collar, black cap and its two tongues."""
    S = K["switch"]
    (a, b, c), (r, q) = S["steps"], S["r"]
    body = turned([(0, a - .8), (r - 1.5, a - .8), (r - .3, a + .6), (r - .3, b - 3), (r, b - 2.4), (r, b - 1), (r - 1, b), (q, b), (q, c - .6), (q - .6, c), (0, c)])
    tongues = [box(s * 3.5 - .4, s * 3.5 + .4, -3, 3, c - 1, c + 8) for s in (-1, 1)]
    return put(join(prism(polygon(6, S["hex"]), 0, a), body, tongues), S["at"], S["axis"])


def clutch_pulley():
    """Pulley with two grooves; the belt runs in the rear one."""
    P = M.COMPRESSOR_PULLEY
    r, (z0, z1) = P["r"], P["z"]
    second = z1 + 5.5
    rim = [(38, z0 - 6), (r - 6, z0 - 6), (r - 2, z0 - 1), (r, z0), *groove(M.PLANE_AC[2], r, M.BELT_AC), (r, z1), (r - 3.5, z1 + 1.5), (r - 11, z1 + 3), (r - 11, z1 + 9), (r - 4, z1 + 10.5), (r - 3, z1 + 11.5), (r - 3, z1 + 13), (r - 5, z1 + 13.5), (38, z1 + 13.5)]
    return put(turned(rim), (cx, cy, 0))


def clutch_plate():
    z = M.COMPRESSOR_PULLEY["z"][1] + 14.2
    r, f = K["plate_r"], K["clutch_front"]
    ring = cut(turned([(24, z), (r, z), (r, z + 4), (r - 4, z + 6), (r - 9, f - 6), (r - 13, f), (r - 18, f), (r - 21, f - 9), (24, f - 11)]), rod(22, (0, 0, z - 1), (0, 0, f + 1)))
    hub = join(cut(rod(26, (0, 0, z), (0, 0, z + 5)), rod(7, (0, 0, z - 1), (0, 0, z + 9))), rod(12, (0, 0, z + 1), (0, 0, z + 12)), put(hex_head(14, 7), (0, 0, z + 11)))
    dots = [rod(4, ((r - 5) * np.cos(a), (r - 5) * np.sin(a), z + 3), ((r - 5) * np.cos(a), (r - 5) * np.sin(a), z + 7.5)) for a in np.radians((60, 180, 300))]
    return put(join(ring, hub, dots), (cx, cy, 0))


def clutch_coil():
    z = M.COMPRESSOR_PULLEY["z"][0] - 6.5
    ring = cut(rod(52, (0, 0, z - 14), (0, 0, z)), rod(26, (0, 0, z - 15), (0, 0, z + 1)))
    return put(ring, (cx, cy, 0))


def bracket():
    """Frame below the compressor, bolted to the block behind the first header tube."""
    B = M.AC_BRACKET
    x1 = B["foot_x"]
    y0, y1 = B["foot"]
    z0, z1 = B["z"]
    low = cy - 58
    under = 224                                                  # the first header tube passes above this height
    plate = lambda z, high: cut(prism(hull([(cx - 40, low, 14), (cx + 40, low, 14), (x1 - 8, y0 - 30, 10), (x1 - 8, high - 10, 10)]), z, z + 9), rod(K["body_r"] + 4, (cx, cy, z - 1), (cx, cy, z + 10)),
                                rod(5.4, (cx - 40, low, z - 1), (cx - 40, low, z + 10)), rod(5.4, (cx + 40, low, z - 1), (cx + 40, low, z + 10)))
    foot = join(box(x1 - 10, x1, y0 - 40, under, z0 + 4, z1 + 4), box(x1 - 10, x1, under - 10, y1 - 20, 246, z1))
    floor = box(cx - 46, x1 - 4, low - 18, low - 10, z0 + 4, z1 - 4)
    bolts = [put(hex_bolt(10, 26, 16), (x1 - 10, y, z), (-1, 0, 0)) for y, z in ((y0 - 24, z0 + 30), (y0 - 24, z1 - 30))]
    bolts += [put(hex_bolt(10, 24, 16), (cx + s * 40, low, z), (0, 0, d)) for s in (-1, 1) for z, d in ((174, -1), (z1 + 10, 1))]
    hose = rod(18, (-107.5, 254.5, 239), (-69, 212, 245))        # the heater's hose passes here to the water pump (models/systems)
    return [cut(join(plate(z0, under), plate(z1, y1 - 20), foot, floor), hose), group(bolts)]


def rear_bracket():
    """Angle of flat steel from the head to the compressor's rear lug."""
    B, r = M.AC_BRACKET, M.AC_BRACKET["tab_r"]
    R = B["rear"]
    (x, y), (z0, z1), (a0, a1), (y0, y1) = B["lug"], R["z"], R["x"], R["y"]
    by, bz = R["bolt"]
    across = prism(np.vstack([hull([(x, y, r), (a1 - 4, y1 - 4, 4), (a1 - 4, y0 + 4, 4)])]), z0, z1)
    along = box(a0, a1, y0, y1, z0, z0 + R["long"])
    angle = cut(join(across, along), rod(4.6, (x, y, z0 - 1), (x, y, z1 + 1)), rod(5.4, (a0 - 1, by, bz), (a1 + 1, by, bz)))
    spacer = rod(8, (a1, by, bz), (-73.2, by, bz))
    bolts = [put(join(hex_bolt(8, 26, 13), rod(9, (0, 0, 0), (0, 0, 1.6))), (x, y, z0), (0, 0, -1)), put(join(hex_bolt(10, 40, 17), rod(10, (0, 0, 0), (0, 0, 2))), (a0, by, bz), (-1, 0, 0))]
    return [angle, spacer, group(bolts)]


def front_bracket():
    """Strip of flat steel from the compressor's front lug, bent towards the head."""
    B, r = M.AC_BRACKET, M.AC_BRACKET["tab_r"]
    F = B["front"]
    (x, y), (z0, z1), (bx, bz), (ex, ez) = B["lug"], F["z"], F["bend"], F["end"]
    (t0, t1, t2), (l0, l1, l2) = F["top"], F["low"]
    tab = prism(hull([(x, y, r + 1), (bx - 14, t0 - 5, 5), (bx + 1, t1 - 3, 3), (bx + 1, l1 + 3, 3), (bx - 14, l0 + 4, 4)]), z0, z1)
    d = np.array([ex - bx, 0, ez - bz])
    n = np.linalg.norm(d)
    side = np.cross(d / n, (0, 1, 0))
    arm = put(prism([(-3, l1), (n, l2), (n, t2), (-3, t1)], -(z1 - z0) / 2, (z1 - z0) / 2), (bx, 0, bz), tuple(side), tuple(d / n))
    return [cut(join(tab, arm), rod(4.6, (x, y, z0 - 1), (x, y, z1 + 1))), put(join(hex_bolt(8, 26, 13), rod(9, (0, 0, 0), (0, 0, 1.6))), (x, y, z1), (0, 0, 1))]


# --- Hoses (car's frame) --------------------------------------------------------------------------------------------------
def ferrule(a, b, r):
    """Pressed sleeve at a hose's end."""
    a, b = np.array(a, float), np.array(b, float)
    return tube([a, a + (b - a) * .5, b], [(0, r), (.12, r + 3), (.8, r + 3), (.86, r + 4), (1, r + 1)], sides=8)


def nut(at, d, flats, long):
    return put(bevel(prism(polygon(6, flats), 0, long), 1), at, d)


def suction_hose():
    S = M.SUCTION_HOSE
    b = K["suction"]
    port = M.to_car([(b["x"], b["y"], b["z"][0])])[0]
    back = -M.AXES[2]
    p = S["path"]
    return [tube(p, S["r"], sides=12), ferrule(np.array(p[0]) + (1, 1, 22), p[0], S["r"]), tube([port + 14 * back, np.array(p[0]) + (1, 1, 20)], 7.6, sides=12), nut(port + 17 * back, -back, 27, 22), ferrule(np.array(p[-1]) + (6, -4, -26), p[-1], S["r"])]


def discharge_hose():
    D = M.DISCHARGE_HOSE
    b = K["discharge"]
    port = M.to_car([(b["x"], b["y"], b["z"][0])])[0]
    back = -M.AXES[2]
    p, q = D["pipe"], D["path"]
    return [tube([port + 14 * back, *p[2:]], 6.4, sides=12), nut(port + 17 * back, -back, 24, 22), ferrule(p[-1], q[1], D["r"]), tube(q, D["r"], sides=12), ferrule(np.array(q[-1]) + (12, 14, 4), q[-1], D["r"])]


def _head(point):
    """A point of the receiver-drier's head, in the car's frame."""
    a, b = (np.array(p) for p in M.DRIER["ends"])
    d = (b - a) / np.linalg.norm(b - a)
    e = np.cross([0, 0, 1.0], d)
    e /= np.linalg.norm(e)
    x, y, z = point
    return b + e * x + np.cross(d, e) * y + d * z


def liquid_hose():
    L = M.LIQUID_HOSE
    p = L["path"]
    seat, far = (_head(q) for q in M.DRIER["nut"])
    away = (far - seat) / np.linalg.norm(far - seat)
    pipe = [far - 4 * away, far + 5 * away, *M.DRIER_PIPE]
    return [tube(p, L["r"], sides=12), ferrule(np.array(pipe[-1]) + (0, -2, -3), (516, 768, 1392), L["r"]), tube([(516, 768, 1393), p[0]], L["r"], sides=12), tube(pipe, 5.4, sides=10), nut(seat + 3 * away, away, 19, 17),
            ferrule(np.array(p[-1]) + (-10, -14, -20), p[-1], L["r"])]


def condenser_pipe():
    c, L = M.CONDENSER, M.CONDENSER_LINE
    end = (c["x"][1] + 10, c["y"][0] + 40, 1799)
    return [tube([_head(q) for q in M.DRIER["elbow"]], [(0, 8.6), (.7, 8.8), (1, 6.4)], sides=12), tube([_head(M.DRIER["elbow"][-1]), *L["pipe"][1:]], 5.4, sides=10), ferrule(L["pipe"][-1], L["hose"][0], 8), tube([*L["hose"], end], 8, sides=12)]


def drier():
    """The can with its rolled seam; its head stands on a short neck."""
    D = M.DRIER
    a, b = (np.array(p) for p in D["ends"])
    d, top = (b - a) / np.linalg.norm(b - a), float(np.linalg.norm(b - a))
    r, (m, n) = D["r"], D["can"]
    can = put(turned([(0, m), (r - 10, m), (r - 2, m + 1), (r, m + 3.5), (r, n - 11), (r + 1.6, n - 9), (r + 1.6, n - 2), (r, n), (r - 5, n), (r - 7, n - 2), (0, n - 2)]), a, d)
    x, y, z, w = D["glass"]
    blocks = [round_off(box(*p, *q, *t), 1.8) for p, q, t in (D["block"], D["end"])]
    ring = turned([(0, 3), (w - 1, 3), (w - 1, z - 6.5), (w, z - 6), (w, z - 3.6), (w - .8, z - 3), (w, z - 2.4), (w, z - .8), (w - .8, z), (8.2, z), (7.8, z - .8), (5.8, z - 1), (5.8, z - 1.6), (0, z - 1.6)])
    threads = [rod(8, np.array(p) - np.array(v) * 6, np.array(p) + np.array(v) * 3.5) for p, v in ((D["nut"][0], (.935, -.337, -.114)), (D["elbow"][0], (-.94, .33, .02)))]
    head = join(blocks, put(ring, (x, y, 0)), threads, rod(11, (0, 0, n - top - 3), (0, 0, -13)))
    return [can, put(head, b, d, np.cross([0, 0, 1.0], d))]


def sight_glass():
    x, y, z, _ = M.DRIER["glass"]
    a, b = (np.array(p) for p in M.DRIER["ends"])
    return put(turned([(0, z - 1.55), (5.6, z - 1.55), (5.6, z - .95), (0, z - .6)]), _head((x, y, 0)), b - a)


def drier_bracket():
    """A sleeve round the lower half of the can that ends in two plates."""
    D = M.DRIER
    a, b = (np.array(p) for p in D["ends"])
    low, high, r = D["sleeve"]
    p, q, s0, s1 = D["plate"]
    plate = lambda x: prism([(p[0] + x, p[1] - 3), (q[0] + x, q[1]), (q[0] + x - 1.6, q[1] - .3), (p[0] + x - 1.6, p[1] - 3)], s0, s1)
    solid = cut(join(rod(r, (0, 0, low), (0, 0, high)), plate(0), plate(-9), box(-6, 0, q[1] - 14, q[1] - 6, 30, 38)), rod(D["r"] + .1, (0, 0, low - 1), (0, 0, high + 1)))
    return put(solid, a, b - a, np.cross([0, 0, 1.0], b - a))


# --- Condenser (car's frame) ------------------------------------------------------------------------------------------------------
def condenser():
    """Flat tubes with upright fins between two end blocks. No fan stands in front of it on this car."""
    c = M.CONDENSER
    (x0, x1), (y0, y1), (z0, z1) = c["x"], c["y"], c["z"]
    ends = [round_off(box(a, b, y0, y1, z0, z1), 2, "|Y") for a, b in ((x0, x0 + c["end"]), (x1 - c["end"], x1))]
    tubes = [box(x0 + c["end"], x1 - c["end"], y - 2.5, y + 2.5, z0 + 2, z1 - 2) for y in np.linspace(y0 + 2.5, y1 - 2.5, c["rows"] + 1)]
    fins = [box(x - .25, x + .25, y0 + 5, y1 - 5, z0 + 4, z1 - 4) for x in np.arange(x0 + c["end"] + c["pitch"] / 2, x1 - c["end"], c["pitch"])]
    return [group(ends), group(tubes), group(fins)]


PARTS = [
    Part("ac-compressor", "Air conditioning compressor (Nippondenso 6P148)", "Compresor de aire acondicionado", lambda: [compressor(), *port_blocks(), compressor_bolts()], "cast aluminium", "scan", "axis, length, lugs and top measured on the scan and in four photos, 1 to 3 mm off; underside estimated", (-330, 260, 60), 8, [(228, "16")]),
    Part("ac-pressure-switch", "Pressure switch", "Interruptor de presión", pressure_switch, "steel", "scan", "axis measured in four photos, 1 mm off; steps and widths from one of them", (-330, 460, 60), 5, [(226, "10")]),
    Part("ac-clutch-pulley", "Compressor pulley, two grooves", "Polea de compresor", clutch_pulley, "steel", "scan", "belt groove measured in four photos, 1 mm off", (-330, 260, 260), 6, [(228, "5")]),
    Part("ac-clutch-plate", "Compressor clutch plate", "Plato de embrague magnético", clutch_plate, "steel", "scan", "photos 162022 and 162024", (-330, 260, 380), 5, [(228, "5")]),
    Part("ac-clutch-coil", "Compressor clutch coil", "Bobina de embrague magnético", clutch_coil, "black painted steel", "drawing", "hidden behind the pulley; drawing", (-330, 260, 160), 7, [(228, "5")]),
    Part("ac-compressor-bracket", "Compressor main bracket", "Soporte principal de compresor", bracket, "black painted steel", "drawing", "hidden below the compressor; drawing, fitted between compressor, block and first header tube", (-230, 60, 60), 9, [(228, "6"), (228, "4")]),
    Part("ac-compressor-bracket-front", "Compressor bracket, upper front", "Soporte superior delantero de compresor", front_bracket, "black painted steel", "scan", "upper edge and bolt measured in photos 151105 and 161625, 1 to 2 mm off; its foot on the head hidden", (-200, 330, 160), 7, [(228, "2")]),
    Part("ac-compressor-bracket-rear", "Compressor bracket, upper rear", "Soporte superior trasero de compresor", rear_bracket, "black painted steel", "scan", "round end measured in two photos, 1 mm off, the angle in three, 2 mm", (-200, 330, -60), 7, [(228, "3"), (228, "30")]),
    Part("ac-suction-hose", "Suction hose, evaporator to compressor", "Manguera de evaporador a compresor", suction_hose, "rubber", "scan", "traced on the scan, 0.4 mm off, and behind the brake servo in seven photos, 1 to 2 mm; its end at the bulkhead hidden", (-60, 460, -160), 4, [(228, "Z 1.40"), (226, "22")], "car"),
    Part("ac-discharge-hose", "Discharge hose, compressor to condenser", "Manguera de compresor a condensador", discharge_hose, "rubber", "scan", "measured in six photos, 1 to 2 mm off, down to the headers; from there to the condenser estimated", (-420, 160, 60), 4, [(228, "23"), (229, "23")], "car"),
    Part("ac-liquid-hose", "Hose from receiver-drier to evaporator", "Manguera de deshidratador a evaporador", liquid_hose, "rubber", "scan", "traced on the scan, 0.4 mm off; its end at the bulkhead estimated", (240, 340, 0), 3, [(229, "Z 1.40"), (226, "17")], "car"),
    Part("ac-condenser-pipe", "Line from condenser to receiver-drier", "Manguera de condensador a deshidratador", condenser_pipe, "rubber", "scan", "from the scan, along its line in three photos, 5 mm off; its last 20 cm to the condenser are hidden and estimated", (300, 60, 160), 3, [(229, "18")], "car"),
    Part("ac-receiver-drier", "Receiver-drier", "Deshidratador", drier, "aluminium", "scan", "cylinder fitted to the scan, 1 mm off; its head measured in up to four photos, 1 to 4 mm off", (260, 200, 60), 5, [(229, "22")], "car"),
    Part("ac-sight-glass", "Sight glass of the receiver-drier", "Mirilla de deshidratador", sight_glass, "green plastic", "scan", "measured in five photos, 1 mm off", (260, 260, 60), 5, [(229, "22")], "car"),
    Part("ac-receiver-drier-bracket", "Receiver-drier bracket", "Soporte de deshidratador", drier_bracket, "black painted steel", "scan", "sleeve and plate measured in up to four photos, 1 mm off; the second plate behind it 3 mm", (320, 160, 60), 6, [(229, "15")], "car"),
    Part("ac-condenser", "Condenser", "Condensador", condenser, "aluminium", "scan", "fins, lower edge and passenger end seen through grille and bumper in photos 161833 and 161839, 10 mm off; the other end and its depth estimated", (0, 60, 700), 9, [(229, "17")], "car"),
]
