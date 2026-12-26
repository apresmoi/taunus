"""Water pump, oil filter, dipstick, senders for oil pressure and water temperature."""
import numpy as np

import measurements as M
from part import Part
from shapes import arc, bevel, box, cut, group, hex_bolt, hull, join, polygon, prism, put, ribbon, rod, rounded, smooth, tube, turned

W = M.WATER_PUMP
wx, wy = M.WATER_PULLEY["at"]
AT = ((wx, wy, 0), (0, 0, 1), (1, 0, 0))
EARS = ((-52, 26), (34, 45.5), (40, -36))                        # [d] three bolts, shop photo DOLF615-3, 5 mm; the upper right one so low that it stays under the head
face = M.BLOCK_FRONT


def pump_housing():
    z0 = face + 1
    base = prism(hull([(0, 0, 43), (-18, -14, 38)]), z0, z0 + 24)
    ears = [prism(hull([(x, y, 11), (x * .55, y * .55, 14)]), z0, z0 + 14) for x, y in EARS]
    snout = turned([(0, z0 + 20), (34, z0 + 20), (30, z0 + 28), (W["snout_r"], z0 + 34), (W["snout_r"] - 1, W["snout"][1] - 1), (W["snout_r"] - 3, W["snout"][1]), (0, W["snout"][1])])
    d = np.array([-.86, -.51, 0])                                # inlet, towards the lower hose
    inlet = [rod(W["inlet_r"], (0, 0, z0 + 21), tuple(d * W["inlet"] + [0, 0, z0 + 21])), rod(W["inlet_r"] + 1.6, tuple(d * (W["inlet"] - 6) + [0, 0, z0 + 21]), tuple(d * (W["inlet"] - 1) + [0, 0, z0 + 21]))]
    h = np.array([-.62, .78, 0])                                 # heater return
    heater = [rod(W["heater_r"] + 2, tuple(h * 30 + [0, 0, z0 + 14]), tuple(h * 60 + [0, 0, z0 + 14])), rod(W["heater_r"], tuple(h * 58 + [0, 0, z0 + 14]), tuple(h * 82 + [0, 0, z0 + 14]))]
    solid = join(base, ears, snout, inlet, heater)
    return cut(solid, rod(W["inlet_r"] - 3.5, tuple(d * 60 + [0, 0, z0 + 21]), tuple(d * (W["inlet"] + 1) + [0, 0, z0 + 21])), rod(W["heater_r"] - 2.5, tuple(h * 62 + [0, 0, z0 + 14]), tuple(h * 83 + [0, 0, z0 + 14])),
               rod(38, (0, 0, z0 - 1), (0, 0, z0 + 16)), rod(9, (0, 0, z0), (0, 0, W["snout"][1] + 1)), *[rod(4.4, (x, y, z0 - 1), (x, y, z0 + 15)) for x, y in EARS])


def pump_rotor():
    """Shaft with hub and impeller."""
    z0 = face - 9
    hub = cut(join(rod(W["hub_r"], (0, 0, W["hub_z"] - 7), (0, 0, W["hub_z"])), rod(14, (0, 0, W["hub_z"] - 10), (0, 0, W["hub_z"]))), *[rod(4, (W["bolt_r"] * np.cos(a), W["bolt_r"] * np.sin(a), W["hub_z"] - 8), (W["bolt_r"] * np.cos(a), W["bolt_r"] * np.sin(a), W["hub_z"] + 1)) for a in np.radians((45, 135, 225, 315))])
    blades = [prism(arc((14, -16), 24, 40, 110, 5) + arc((14, -16), 21.5, 110, 40, 5), z0 + 3, z0 + 13).rotate((0, 0, 0), (0, 0, 1), a) for a in range(0, 360, 60)]
    return join(rod(8, (0, 0, z0), (0, 0, W["hub_z"] + 14)), hub, rod(33, (0, 0, z0), (0, 0, z0 + 3)), blades, rod(12, (0, 0, z0), (0, 0, z0 + 14)))


def pump_gasket():
    return cut(join(prism(hull([(0, 0, 44), (-18, -14, 39)]), face + .05, face + .9), [prism(hull([(x, y, 11), (x * .55, y * .55, 14)]), face + .05, face + .9) for x, y in EARS]), rod(37, (0, 0, face - 1), (0, 0, face + 2)), *[rod(4.4, (x, y, face - 1), (x, y, face + 2)) for x, y in EARS])


def pump_bolts():
    return group([put(hex_bolt(8, 28, 13), (x, y, face + 15)) for x, y in EARS])


def oil_filter():
    """A smooth can, held a little off its seat because it leans."""
    F = M.OIL_FILTER
    r, n, e = F["r"], F["long"], F["edge"]
    end = [(r - e + e * np.cos(q), n - e + e * np.sin(q)) for q in np.radians((0, 18, 36, 54, 72, 90))]
    return put(turned([(0, 3), (34, 3), (35, 5), (r - 1, 5), (r, 6), *end, (0, n)]), F["at"], F["lean"])


def dipstick_tube():
    p = M.DIPSTICK["tube"]
    x, y, (boss, nut, _) = M.INTAKE["stud"]
    strap = cut(join(box(x, 169, y - 5.5, y + 5.5, boss - 2.2, boss - .2), rod(9, (x, y, boss - 2.2), (x, y, boss - .2))), rod(4.4, (x, y, boss - 5), (x, y, boss + 5)))
    sleeve = tube([np.array(p[2], float) + (3.8, 16, 0), p[2], np.array(p[2], float) + (-2.6, -14, 0)], 7.2, sides=12)
    collar = tube([np.array(p[0], float) + (-3.6, -10.5, -.8), p[0], np.array(p[0], float) + (3.2, 11, 0)], [(0, 6.5), (.35, 10.3), (.8, 10.3), (1, 9)], sides=14)
    return [tube(p, 5.6, sides=10, bore=4.4), strap, sleeve, collar]


def dipstick():
    """Blade in its tube, with a flat strip bent over as the handle."""
    D = M.DIPSTICK
    wide, thick = D["strip"]
    path = M.to_engine(smooth(D["handle"], 60))
    section = [(-thick / 2, -wide / 2), (thick / 2, -wide / 2), (thick / 2, wide / 2), (-thick / 2, wide / 2)]
    p = [np.array(q, float) for q in D["tube"]]
    return [ribbon(path, section, closed=False, up=np.array(D["flat"]) @ M.AXES.T), tube([path[0], *p], 2.2, sides=6)]


def _along_sender(q):
    axis = np.array(M.OIL_SENDER["axis"], float)
    return np.array(M.OIL_SENDER["at"]) + axis / np.linalg.norm(axis) * q


def oil_sender():
    """Can of the oil pressure gauge on a T-piece at the rear of the head."""
    S, T = M.OIL_SENDER, M.OIL_TEE
    (n0, n1, n), (f0, f1, f), (c0, c1, r) = S["neck"], S["flange"], S["can"]
    can = turned([(0, n0), (n, n0), (n, n1), (f - .8, f0), (f, f0 + .8), (f, f1 - .8), (f - .8, f1), (r, f1), (r, c0 - 1), (r - 1.4, c0 + 3), (r - 6, c1 - 2), (9, c1), (0, c1)])
    (x0, x1), (y0, y1), (z0, z1) = T["block"]
    arm, middle = np.array(T["lean"]) / np.linalg.norm(T["lean"]), np.array(T["arm"])
    block = bevel(box(x0, x1, y0, y1, z0, z1), 1.5, ">X")
    tee = join(block, put(prism(rounded(-7.5, 7.5, -7, 7, 2), 0, 21), middle, arm, (1, 0, 0)), put(rod(7.5, (0, 0, 20), (0, 0, M.OIL_SWITCH["hex"][0] + .3)), middle, arm), rod(6.5, (70, middle[1], middle[2]), (x0 + 1, middle[1], middle[2])))
    return [put(can, S["at"], S["axis"]), tee]


def oil_sender_boot():
    """Rubber cap over the terminal. It is closed: no wire leaves it on this car."""
    S = M.OIL_SENDER
    foot, tip, r = _along_sender(S["can"][1] - 1), np.array(S["tip"]), S["boot_r"]
    long = np.linalg.norm(tip - foot)
    return [put(turned([(0, 0), (10, 0), (9.6, 2), (7, 4.5), (r + .6, 7), (r, 12), (r, long - 2), (r - 1.5, long - .4), (0, long)]), foot, tip - foot)]


def oil_switch():
    """Small brass switch of the warning lamp with its pink wire."""
    T, W = M.OIL_TEE, M.OIL_SWITCH
    a, b, wide = W["hex"]
    c, d = W["end"]
    body = join(bevel(prism(polygon(6, wide), a, b), .8), rod(7.5, (0, 0, b), (0, 0, c)), box(-3.4, 3.4, -2.6, 2.6, c - 1, d))
    return [put(body, T["arm"], T["lean"], (1, 0, 0)), tube(W["wire"], 1.7, sides=6)]


def temperature_sender():
    """Coolant sender in its adapter on the side of the block."""
    adapter = join(rod(9, (0, 0, -8), (0, 0, 1)), bevel(prism(polygon(6, 22), 0, 12), .8), rod(8.5, (0, 0, 12), (0, 0, 17)))
    sender = join(bevel(prism(polygon(6, 17), 17, 26), .8), rod(6.5, (0, 0, 26), (0, 0, 34)), box(-3.2, 3.2, -.5, .5, 34, 42))
    return put(join(adapter, sender), M.TEMPERATURE_SENDER, (1, 0, 0))


PARTS = [
    Part("water-pump", "Water pump housing", "Cuerpo de bomba de agua", lambda: [pump_housing(), pump_bolts()], "cast iron", "drawing", "centre and the snout's width and reach measured in photos, 3 and 1 mm; the rest from shop photo DOLF615, its size from the 82 mm bore", (-120, 60, 170), 11, [(257, "1"), (257, "3")], place=AT),
    Part("water-pump-shaft", "Water pump shaft, hub and impeller", "Eje, maza e impulsor de bomba de agua", pump_rotor, "steel", "drawing", "shop photo DOLF615", (-120, 60, 240), 10, [(257, "4"), (257, "5"), (257, "7")], place=AT),
    Part("water-pump-gasket", "Water pump gasket", "Junta de bomba de agua", pump_gasket, "gasket", "drawing", "outline of the housing", (-120, 60, 110), 12, [(257, "2")], place=AT),
    Part("oil-filter", "Oil filter", "Filtro de aceite", oil_filter, "white painted steel", "scan", "smooth white can with red Motorcraft print; its sides, end and print measured in four photos, 2 to 4 mm off, its lean anywhere from 0 to 7 degrees. The Wega WO-300 listed for this car is 93 x 130 mm", (260, -60, -40), 7, [(255, "2")]),
    Part("dipstick-tube", "Dipstick tube", "Tubo de varilla de aceite", dipstick_tube, "dark steel", "scan", "collar and upper two thirds measured in four photos, 1 mm off, its strap too; the end at the block estimated", (200, 80, -60), 9, [(255, "14")]),
    Part("dipstick", "Oil dipstick", "Varilla de nivel de aceite", dipstick, "steel", "scan", "handle measured in three photos, 0.4 mm off; its blade follows the tube", (200, 260, -60), 3, [(255, "15")]),
    Part("oil-pressure-gauge", "Oil pressure sender for the gauge, on its T-piece", "Bulbo de presión de aceite del manómetro, con conector T", lambda: [*oil_sender(), *oil_sender_boot()], "dark steel", "scan",
         "can, thread and T-piece measured in three to four photos, 1 mm off across them, 3 mm in height. No wire leaves its rubber cap on this car", (200, 130, -140), 7, [(247, "44"), (247, "45")]),
    Part("oil-pressure-switch", "Oil pressure switch for the warning lamp", "Interruptor de presión de aceite de la luz testigo", oil_switch, "brass", "scan", "measured in photos 161611 and 161615, 2 to 4 mm off; its pink wire in four photos, 0.2 mm, but laid on the valve cover", (120, 130, -230), 6, [(247, "10")]),
    Part("temperature-gauge", "Coolant temperature sender with adapter", "Bulbo de temperatura de agua con adaptador", temperature_sender, "brass", "drawing", "hidden on this car; place from manual p. 115, fig. 99, good to about 15 mm", (260, 0, -60), 8, [(240, "8")]),
]
