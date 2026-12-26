"""Fuse box with its covers, headlamp relay, horns."""
import numpy as np

import measurements as M
from part import Part
from shapes import box, cone, cut, group, hex_head, join, loft, prism, put, rod, round_off, rounded, tube, turned

UP = (0, 1, 0)
flat = lambda points, y0, y1: put(prism([(x, -z) for x, z in points], y0, y1), (0, 0, 0), UP, (1, 0, 0))
post = lambda r, x, z, y0, y1: rod(r, (x, y0, z), (x, y1, z))
B = M.FUSE_BOX


def fuse_box():
    """The black box on its two screws, with the plugs and bare tongues on its side towards the car's middle."""
    (y0, y1), mid = B["base_y"], sum(z for _, z in B["screws"])
    front = B["base"]
    outline = [*front, *[(x + 1, mid - z) for x, z in front[::-1]]]
    inside = [(x + (1.6 if x < 543 else -1.6), z + (1.6 if z < mid / 2 else -1.6)) for x, z in outline]
    base = cut(flat(outline, y0, y1), flat(inside, y1 - 6, y1 + 1))
    seats = [post(6, x, z, y0, B["screw_y"][0]) for x, z in B["screws"]]
    block = flat([(527.5, 860.5), (558.5, 860.5), (557.8, 946), (525.8, 946)], y0 + 2, B["y"][0] + 2)
    plugs = [box(B["socket_x"], 528, 787, 797, z - w / 2, z + w / 2) for z, w in B["sockets"]]
    tongues = [cut(box(x, 528, B["blade_y"] - .8, B["blade_y"], z - 3.2, z + 3.2), post(1.1, x + 4.9, z, 790, 796)) for z, x in B["blades"]]
    clips = [box(x, x + 1.2, B["y"][0] + 1, B["y"][1] - 5, z - 3, z + 3) for z, _, _ in M.FUSES for x in (528.8, 554.4)]
    spacers = [post(4, x, z, B["screw_y"][0], B["screw_y"][1]) for x, z in B["screws"]]
    heads = [put(cut(turned([(0, 0), (5.2, 0), (5.2, .8), (4, 2), (2, 2.6), (0, 2.7)]), box(-2.4, 2.4, -.5, .5, 1.4, 4), box(-.5, .5, -2.4, 2.4, 1.4, 4)), (x, B["screw_y"][1], z), UP) for x, z in B["screws"]]
    return [join(base, seats, block, plugs), group(tongues + clips), group(spacers), group(heads)]


def fuse():
    """A torpedo fuse with its bare strip on the outside."""
    body = join(cone(1.7, 2.9, (-12.4, 0, 0), (-9.6, 0, 0)), rod(2.9, (-9.6, 0, 0), (9.6, 0, 0)), cone(2.9, 1.7, (9.6, 0, 0), (12.4, 0, 0)))
    return join(body, box(-9.6, 9.6, 2.5, 3.2, -1.1, 1.1))


def fuse_cover():
    y0, y1 = B["y"]
    corner = lambda ring, y: [(x, y, z) for x, z in ring]
    smaller = lambda ring, d: [(x + (d if x < 543 else -d), z + (d if z < 900 else -d)) for x, z in ring]
    outer = round_off(loft([corner(B["skirt"], y0), corner(B["cover"], y1)]), 2.5, ">Y")
    inner = loft([corner(smaller(B["skirt"], 1.5), y0 - .1), corner(smaller(B["cover"], 1.5), y1 - 1.5)])
    hook = flat([(531.5, 947), (537, 947), (536.5, 955), (532, 955)], y0 + 2, y0 + 3.5)
    return [join(cut(outer, inner), hook)]


def splash_cover():
    """The black cover over all of it: top folded along a ridge, a rim over the plugs, open below that for the wires."""
    S = M.FUSE_COVER

    def under(points, drop):
        """All that lies above a plane through some points, lowered a little."""
        p = np.array(points, float)
        middle = p.mean(0)
        up = np.linalg.svd(p - middle)[2][2]
        return put(box(-150, 150, -150, 150, 0, 60), middle - [0, drop, 0], up * np.sign(up[1]), (0, 0, 1))

    middle = np.mean(S["outline"], axis=0)
    inside = [q + (middle - q) * (2.2 / np.linalg.norm(middle - q)) for q in np.array(S["outline"])]
    inside[0], inside[-1] = inside[0] + [-14, 0], inside[-1] + [-14, 0]      # no wall on the side of the wires
    shell = lambda ring, y, drop: cut(flat(ring, y, 840), under(S["inner"], drop), under(S["outer"], drop))
    a, b = (np.array([x, 805.6, z]) for x, z in S["rim"])
    rim = put(join(box(0, np.linalg.norm(b - a), -3.6, 3.6, -1.2, 1.2), box(0, np.linalg.norm(b - a), -3.6, -1.6, -3.5, 1.2)), a, UP, b - a)
    tab = box(a[0] - 5, a[0] + 5, a[1] - 9, a[1] + 1.2, a[2] - 5, a[2] + 1)
    return join(cut(shell(S["outline"], S["low"], 0), shell(inside, S["low"] - 1, 2)), rim, tab)


RELAY = M.HEADLAMP_RELAY
sideways = lambda outline, x0, x1: put(prism(outline, x0, x1), (0, 0, 0), (1, 0, 0), UP)      # outline of (y, z), depth along x


def relay_can():
    """Pressed steel can that opens towards the engine, on a strap with one screw."""
    (x0, x1), (y0, y1), (z0, z1) = RELAY["x"], RELAY["y"], RELAY["z"]
    can = sideways(rounded(y0 + 1.8, y1 - 1.8, z0 + 1.8, z1 - 1.8, 7), x0 + 1, x1)
    can = cut(join(round_off(can, 7, ">X"), sideways(rounded(y0, y1, z0, z1, 8.5), x0, x0 + 4)), sideways(rounded(y0 + 3, y1 - 3, z0 + 3, z1 - 3, 6), x0 - 1, x1 - 1.2))
    a, b, end = RELAY["strap"]
    y, z = RELAY["screw"]
    strap = box(x1 - .2, x1 + 1.3, a, b, z0 + 10, end)
    return [join(can, strap), put(turned([(0, 0), (4.6, 0), (4.6, 1), (3.2, 1.6), (3, 3), (0, 3.6)]), (x1 - .2, y, z), (-1, 0, 0))]


def relay_plate():
    (y0, y1), (z0, z1) = RELAY["y"], RELAY["z"]
    return sideways(rounded(y0 + 3.1, y1 - 3.1, z0 + 3.1, z1 - 3.1, 6), RELAY["plate"], RELAY["plate"] + 2)


def relay_terminals():
    p = RELAY["plate"]
    parts = []
    for y, a, b in RELAY["angles"]:                              # an angle above each pair of fuses and one below
        parts.append(join(box(605.2, p, y - .5, y + .5, a, b), box(p - 1, p, y - .5, y + 6.6, a, b), [put(rod(1.6, (0, 0, 0), (0, 0, .8)), (p - 1, y + 3.6, z), (-1, 0, 0)) for z in (a + 3, b - 3.6)]))
        parts += [join(box(603.5, p, y - 25.6, y - 24.6, z - 4, z + 4), box(p - 1, p, y - 31, y - 24.6, z - 4, z + 4)) for z in (a + 4, b - 4)]
    spades = [box(601, p, y - .4, y + .4, z - 3.15, z + 3.15) for y, z in RELAY["spades"]]
    return group(parts + spades)


def relay_fuses():
    return group([put(fuse(), (608.5, y, z), (0, 0, 1), UP) for y, z in RELAY["fuses"]])


def horn(k):
    """Disc horn on a spring steel bracket."""
    R = 52 if k == 0 else 58
    disc = turned([(0, -16), (18, -16), (30, -10), (R - 8, -6), (R, -4), (R, 1), (R - 8, 4), (28, 9), (12, 11), (0, 11)])
    grille = cut(rod(24, (0, 0, 8), (0, 0, 13)), *[box(-25, 25, y, y + 2.4, 11, 14) for y in range(-20, 21, 6)])
    strap = join(box(-10, 10, -3, 78, -22, -19), rod(5, (0, 0, -23), (0, 0, -14)), box(-10, 10, 74, 78, -22, 6))
    s, reach = ((-1, 60), (1, 40))[k]                            # its short lead ends where the loom of models/wiring does
    terminals = box(min(6 * s, 14 * s), max(6 * s, 14 * s), -34, -24, -20, -8)
    lead = tube([(10 * s, -30, -14), (22 * s, -34, -14), (32 * s, -39, -14), (reach * s, -41, -13.7)], 2, sides=8)
    return [join(disc, grille, terminals), strap, lead]


PARTS = [
    Part("fuse-box", "Fuse box", "Caja de fusibles", fuse_box, "black plastic", "scan", "measured in photos 161719 and 161727, taken without its black cover, 1 mm off; the type with seven fuses, from 1983", (120, 330, -160), 5, [(196, "17")], "car"),
    Part("fuse-box-cover", "Fuse box cover, clear, with labels", "Tapa transparente de caja de fusibles", fuse_cover, "clear plastic", "scan", "corners measured in the same two photos, 0.5 mm off", (120, 480, -160), 2, [(196, "18")], "car"),
    Part("fuse-box-splash-cover", "Black cover over the fuse box", "Cubierta de caja de fusibles", splash_cover, "black plastic", "scan", "corners measured in four photos, 1 to 3 mm off, and on the scan; 71BG 14A076 CA is cast on it", (120, 640, -160), 1, [(196, "19")], "car"),
    *[Part(f"fuse-{k + 1}", f"Fuse {k + 1}: {what}", f"Fusible {k + 1}: {es}", fuse, "ceramic", "scan", "place and circuits read through the cover in photo 161727; torpedo fuse, 25 mm; catalogue p. 199: five of 16 A and two of 8 A",
           (120, 420, -160), 3, [(196, "33"), (196, "34")], "car", place=((541.6, 804.0, z), (0, 0, 1), (1, 0, 0))) for k, (z, what, es) in enumerate(M.FUSES)],
    Part("headlamp-relay", "Headlamp relay (13K047-A), its can and strap", "Relay de faros con soporte", relay_can, "green-grey painted steel", "scan", "corners measured in photos 161704 and 161708, 1 mm off", (260, 260, 0), 4, [(196, "30")], "car"),
    Part("headlamp-relay-plate", "Base plate of the headlamp relay", "Placa base del relay de faros", relay_plate, "dark red plastic", "scan", "place measured in the same two photos, 1 mm off", (200, 290, 0), 3, [(196, "30")], "car"),
    Part("headlamp-relay-terminals", "Terminals of the headlamp relay", "Terminales del relay de faros", relay_terminals, "brass", "scan", "the front ones measured in the same two photos, under 1 mm off, the rear ones in one of them", (130, 320, 0), 2, [(196, "30")], "car"),
    Part("headlamp-relay-fuses", "Four 8 A fuses of the headlamps, in their relay", "Cuatro fusibles de 8 A de los faros, en el relay", relay_fuses, "ceramic", "scan", "the front two measured in the same two photos, 1 mm off; the owner's manual has four of 8 A here", (60, 350, 0), 1, [(196, "34")], "car"),
    Part("horn-high", "Horn, high tone", "Bocina, tono alto", lambda: horn(0), "black painted steel", "estimated", "hidden in every photo; place and size estimated, shape from the drawing", (-160, 60, 700), 9, [(196, "38")], "car", place=(M.HORNS[0], (0, 0, 1), (1, 0, 0)), id="horn"),
    Part("horn-low", "Horn, low tone", "Bocina, tono bajo", lambda: horn(1), "black painted steel", "estimated", "hidden in every photo; place and size estimated, shape from the drawing", (160, 60, 700), 9, [(196, "39")], "car", place=(M.HORNS[1], (0, 0, 1), (1, 0, 0)), id="horn"),
]
