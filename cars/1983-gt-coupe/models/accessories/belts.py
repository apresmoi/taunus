"""Pulleys and V belts as they run on this car, with the cast bracket that carries the idler and the steering pump."""
import numpy as np

import measurements as M
from part import Part
from shapes import belt_loop, bevel, box, cut, group, hex_bolt, hull, join, polygon, prism, put, ribbon, rod, round_off, turned

ALONG = (0, 0, 1)


def groove(z, outer, belt, deep=1.5):
    """Profile points of a V groove at the rim, from the rear side to the front one."""
    t, b, h = belt["top"] / 2 + .35, belt["bottom"] / 2, belt["high"] + deep
    return [(outer, z - t), (outer - h, z - b), (outer - h, z + b), (outer, z + t)]


def crank_pulley():
    C = M.CRANK_PULLEY
    r, s = C["r"], C["r_steer"]
    wheel = [(24, C["rear"]), (r - 2, C["rear"]), (r, C["rear"] + 2), *groove(M.PLANE_FAN[0], r, M.BELT_FAN), *groove(M.PLANE_AC[0], r, M.BELT_AC), (r, M.PLANE_AC[0] + 8.6), (r - 1.5, M.PLANE_AC[0] + 9.2),
             (s + 2, M.PLANE_AC[0] + 9.2), *groove(M.PLANE_STEER[0], s, M.BELT_STEER), (s, C["front"] + 6), (s - 8, C["front"] + 7), (34, C["front"] + 7), (31, C["seat"] + 3), (24, C["seat"])]
    solid = join(turned(wheel), rod(C["hub"], (0, 0, C["hub_rear"]), (0, 0, C["rear"] + 2)))
    return cut(solid, rod(C["bore"], (0, 0, C["hub_rear"] - 1), (0, 0, C["seat"] - 1)), rod(7.6, (0, 0, C["seat"] - 5), (0, 0, C["seat"] + 5)), rod(30.5, (0, 0, C["seat"] + .2), (0, 0, C["front"] + 20)),
               box(-2.6, 2.6, 0, 20.8, C["hub_rear"] - 1, C["seat"] - 1))


def water_pump_pulley():
    P = M.WATER_PULLEY
    z0, z1, r = *P["z"], P["r"]
    c, face = P["cup"], P["face"]
    rim = [(r - 13, z0), (r, z0), *groove(M.PLANE_FAN[1], r, M.BELT_FAN), (r, z1), (c + 2, z1), (c, z1 + 2), (c, face - 3), (c - 1, face - 1), (c - 3, face), (16, face), (16, face - 2.5), (c - 3.5, face - 2.5), (c - 2.5, face - 3.5),
           (c - 2.5, z1 - 2.5), (r - 13, z1 - 2.5)]
    holes = [rod(4.4, (M.WATER_PUMP["bolt_r"] * np.cos(a), M.WATER_PUMP["bolt_r"] * np.sin(a), face - 5), (M.WATER_PUMP["bolt_r"] * np.cos(a), M.WATER_PUMP["bolt_r"] * np.sin(a), face + 5)) for a in np.radians((45, 135, 225, 315))]
    return put(cut(turned(rim), *holes), (*P["at"], 0))


def idler_pulley():
    I = M.IDLER
    (z0, z1), (a, b), r = I["z"], I["lips"], I["r"]
    z = (z0 + z1) / 2
    lip = lambda edge, side: [(r - 2.2, edge), (r - .6, edge + .6 * side), (r, edge + 1.4 * side)]      # rounded over
    rim = [(13, z0 + 3), (24, z0 + 3), (28, z - 3), (r - 14, z - 4), (r - 8, z0 + 2.5), *lip(z0, 1), (r - .8, a), *groove(M.PLANE_AC[1], I["belt_r"], M.BELT_AC), (r - .8, b), *lip(z1, -1)[::-1], (r - 8, z1 - 2.5), (r - 14, z + 4), (28, z + 3), (24, z1 - 3), (13, z1 - 3)]
    hub = cut(join(rod(13.2, (0, 0, z0 - 1), (0, 0, z1 - 2)), put(hex_bolt(12, 20, 19), (0, 0, z1 - 3))), rod(11.1, (0, 0, z0 - 2), (0, 0, z0 + 2.7)))
    return put(join(turned(rim), hub), (*I["at"], 0))


def idler_slider():
    """The round block that carries the idler; turning it about its bolt tightens the belt."""
    x, y = M.IDLER["at"]
    B = M.PUMP_BRACKET
    z0, z1 = B["idler_boss_z"]
    bx, by = B["idler_boss"]
    block = bevel(rod(B["idler_r"], (bx, by, z0), (bx, by, z1)), 1.5)
    neck = prism(hull([(bx, by, 13), (x, y, 15)]), z0 + 6, z1)
    bolt = join(rod(5, (bx, by, B["lip"][3] - 4), (bx, by, z1 + 1)), bevel(rod(6.5, (bx, by, z1), (bx, by, z1 + 3.4)), 1.5), put(join(prism(polygon(6, 17), 2, 11), rod(10.5, (0, 0, 0), (0, 0, 2))), (bx, by, B["lip"][3]), (0, 0, -1)))
    return [join(block, neck, rod(11, (x, y, z1 - 1), (x, y, M.IDLER["z"][0] + 2.5))), bolt]


def pump_bracket():
    """Cast aluminium arm from the front of the head to the idler and the steering pump."""
    B = M.PUMP_BRACKET
    y1, t = B["top"], B["wall"]
    top = prism([(x, -z) for x, z in B["plate"]], y1 - t, y1)
    window = prism([(x, -z) for x, z in B["window"]], y1 - t - 1, y1 + 1)
    top = round_off(cut(top, window), 2.0, "|Z")
    up = lambda s: put(s, (0, 0, 0), (0, 1, 0), (1, 0, 0))        # drawn in x and -z, height along y
    x0, x1, z0, z1 = B["beam"]
    beam = box(x0, x1, y1 - B["beam_deep"], y1, z0, z1)
    ears = [round_off(prism(B["ear_outline"], z1 - B["ear"], z1), 3, "|Z"),
            prism(hull([(*B["hinge"], 15), (x0 + 9, y1 - 9, 9), (x1 + 4, y1 - 8, 8), (x0 + 4, y1 - 30, 5)]), z0, z0 + B["ear"])]
    hinge = join(rod(5.4, (*B["hinge"], z0 - 6), (*B["hinge"], z1 + 12)), put(prism(polygon(6, 16), 0, 7), (*B["hinge"], z0 - 7)))
    (f0, f1), side = B["foot_z"], M.HEAD_HALF + 1.0
    foot = box(side, side + 13, y1 - 52, y1, f0, f1)
    lx, ly, lr, lz = B["lip"]
    boss = cut(prism(hull([(lx, ly, lr), (x0 + 4, y1 - 5, 5), (x0 + 4, ly - lr + 5, 5)]), lz, B["idler_boss_z"][0]), rod(5.2, (*B["idler_boss"], lz - 1), (*B["idler_boss"], lz + 40)))
    body = join(up(top), beam, ears, foot, boss)
    holes = [rod(5.6, (*B["hinge"], z0 - 1), (*B["hinge"], z1 + 1))]
    return [cut(body, *holes), group([put(hex_bolt(10, 30, 16), (side + 13, y1 - q, z), (1, 0, 0)) for q, z in ((38, f0 + 11), (38, f1 - 11), (22, f0 + 11))] + [hinge])]


def steering_pulley():
    """Pressed on the pump's shaft; the neck of its hub is for a puller."""
    P = M.STEER_PULLEY
    r, front, (web, deep), top = P["r"], P["z"][1], P["web"], P["hub"][0][1]
    w = front - P["z"][0]                                         # local z = 0 is the front rim
    rim = [(P["shaft"], -w - 4), (22, -w - 4), (26, -13.5), (web, -12.5), (r - 8, -w + 1), (r - 1, -w), (r, -w + .6), *groove(-w / 2, r, M.BELT_STEER), (r, -.6), (r - .6, 0), (r - 4, -.8), (web, deep), (web - 6, deep - 1), (P["hub"][-1][0] + 3, deep - 1.2), *P["hub"][::-1], (P["shaft"], top)]
    shaft = cut(rod(P["shaft"], (0, 0, -w - 4), (0, 0, top - 1)), rod(4.6, (0, 0, top - 12), (0, 0, top)))
    return put(join(turned(rim), shaft), (*P["at"], front), (*P["lean"], 1))


def belt(circles, planes, B):
    """A belt round its pulleys, each with a plane of its own along the engine."""
    loop, long = belt_loop(circles)
    on = np.array([abs(np.hypot(*(loop - (x, y)).T) - r) for x, y, r in circles]).argmin(0)      # which pulley a point lies on
    section = [(0, -B["top"] / 2), (0, B["top"] / 2), (-1.2, B["top"] / 2), (-B["high"], B["bottom"] / 2), (-B["high"], -B["bottom"] / 2), (-1.2, -B["top"] / 2)]
    points = np.c_[loop, np.zeros(len(loop))]
    points[:, 2] = np.choose(on, [plane(loop) if callable(plane) else np.full(len(loop), plane) for plane in planes])
    return ribbon(points, section), long


FAN = [(0, 0, M.CRANK_PULLEY["r"] + .3), (*M.WATER_PULLEY["at"], M.WATER_PULLEY["r"] + .3), (*M.ALTERNATOR["at"], M.ALTERNATOR["pulley_r"] + .3)]
AC = [(0, 0, M.CRANK_PULLEY["r"] + .3), (*M.IDLER["at"], M.IDLER["belt_r"]), (*M.COMPRESSOR_PULLEY["at"], M.COMPRESSOR_PULLEY["belt_r"])]
STEER = [(0, 0, M.CRANK_PULLEY["r_steer"] + .3), (*M.STEER_PULLEY["at"], M.STEER_PULLEY["r"] + .3)]


def on_pump(points):
    """The plane of the leaning steering pulley."""
    return M.PLANE_STEER[1] - (points - M.STEER_PULLEY["at"]) @ M.STEER_PULLEY["lean"]


PARTS = [
    Part("crankshaft-pulley", "Crankshaft pulley, three grooves", "Polea de cigüeñal de tres canales", crank_pulley, "steel", "scan",
         "seen from underneath in two photos: rims, spacing and centre; radius good to 2 mm, the front groove's radius lies between what they show and what the belt AVX13x1100 asks for", (0, 0, 330), 9, [(259, "2")]),
    Part("water-pump-pulley", "Water pump pulley", "Polea de bomba de agua", water_pump_pulley, "steel", "scan", "axis and rims measured in seven photos, 3 mm, its cup in four; its radius of 75.5 mm, 2 less than measured, leaves 2 mm to the crankshaft pulley", (-20, 0, 250), 8, [(259, "1")]),
    Part("idler-pulley", "Idler pulley, tightens the A/C belt", "Polea tensora de correa A/A", idler_pulley, "black painted steel", "scan", "both lips measured in five photos, 1 mm off", (60, 0, 330), 7, [(229, "9")]),
    Part("idler-bracket", "Idler eccentric", "Soporte excéntrico de polea tensora", idler_slider, "cast iron", "scan", "place and outline from the photos", (110, 40, 260), 8, [(229, "10")]),
    Part("pump-bracket", "Bracket for idler and steering pump", "Soporte de bomba de dirección y tensor", pump_bracket, "rough aluminium", "scan", "outline from the scan; foot at the head estimated", (200, 120, 200), 11, [(189, "2")]),
    Part("steering-pump-pulley", "Power steering pump pulley", "Polea de bomba de dirección", steering_pulley, "steel", "scan", "rims, hub and web measured in four photos, 1 mm off", (160, 0, 330), 7, [(189, "36")]),
    Part("fan-belt", "Belt for water pump and alternator, 10 mm", "Correa de ventilador y alternador", lambda: belt(FAN, M.PLANE_FAN, M.BELT_FAN)[0], "belt rubber", "scan", "runs round the measured pulleys; width from catalogue p. 260", (-60, -30, 300), 6, [(259, "5")]),
    Part("ac-belt", "Air conditioning belt, 13 mm (A 52 / 1321)", "Correa de compresor A/A", lambda: belt(AC, M.PLANE_AC, M.BELT_AC)[0], "belt rubber", "scan", "runs round the measured pulleys; size printed on the belt", (-60, 40, 380), 5, [(230, "29")]),
    Part("steering-belt", "Power steering belt, AVX 13 x 1100", "Correa de dirección hidráulica", lambda: belt(STEER, [M.PLANE_STEER[0], on_pump], M.BELT_STEER)[0], "belt rubber", "scan", "runs round the measured pulleys; size printed on the belt", (100, -20, 440), 4, [(189, "17")]),
]
