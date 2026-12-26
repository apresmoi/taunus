"""Air filter, carburettor with its choke, throttle linkage, intake manifold, fuel pump, crankcase ventilation."""
import numpy as np

import measurements as M
from part import Part
from shapes import (arc, ball, bevel, box, cone, cut, group, hex_bolt, hex_head, hex_nut, hull, join, loft, pipe, polygon, prism, put, ribbon, rod, round_off, rounded,
                    tube, turned)

UP = (0, 1, 0)
F, C = M.FILTER, M.CARB
u = np.array(F["axis"]) / np.linalg.norm(F["axis"])
_x = np.array([1.0, 0, 0]) - u[0] * u
_x /= np.linalg.norm(_x)
LID = (F["at"], tuple(u), tuple(_x))                             # the filter's own frame: x to the driver's side, y to the rear, z up
_axes = np.stack([_x, np.cross(u, _x), u])


def on_lid(x, z, h=0.0):
    """A point of the car seen from above, in the filter's frame."""
    y = F["at"][1] + (h - (x - F["at"][0]) * u[0] - (z - F["at"][2]) * u[2]) / u[1]
    return _axes @ (np.array([x, y, z]) - F["at"])


# --- Air filter --------------------------------------------------------------------------------------------------------
def lid():
    p, r = F["lid"], F["r"]
    skin = turned([(0, p[0][1] - 1.5), *[(q, h - 1.5) for q, h in p[1:-1]], (r - 1.5, p[-1][1] - 1), (r - 1.5, F["lid_edge"]), (r, F["lid_edge"]), (r, p[-1][1]), *p[-2::-1]])
    holes = [rod(4, (*on_lid(x, z)[:2], -20), (*on_lid(x, z)[:2], 20)) for x, z in F["wings"]]
    return [cut(skin, *holes), put(hex_head(13, 7, 17), (*on_lid(*F["bolt"])[:2], 1.5))]


def housing():
    """Bowl with its floor below the rim, a well down to the carburettor and the inlet."""
    r, b, e = F["r"] - .7, F["bottom"], F["rim"]
    bowl = turned([(0, b), (147, b), (153, b + 1), (158.5, b + 2.6), (163, b + 5.4), (166, b + 9.2), (167.5, e - 2), (r - 2.5, e), (r, e + 2.5), (r, F["lid_edge"] - 1),
                   (r - 1.5, F["lid_edge"] - 1), (r - 1.5, e + 3.2), (r - 3.2, e + 1.5), (166.4, e - .5), (164.6, b + 9.8), (161.9, b + 6.4), (157.9, b + 4), (152.6, b + 2.5), (146.8, b + 1.5), (0, b + 1.5)])
    outer, inner, grooves = inlet()
    solid = cut(join(bowl, cut(outer, rod(r - 2, (0, 0, b - 30), (0, 0, 10)), rod(r + 2, (0, 0, F["lid_edge"] - .4), (0, 0, 10)))), inner, grooves)
    around = lambda grow: hull([(*q, C["bore"] / 2 + grow) for q in C["barrels"]])
    well = cut(flat(around(13), F["well"], 800), flat(around(11.6), F["well"] + 1.4, 801), flat(around(5.4), F["well"] - 1, F["well"] + 3))
    inside = lambda s: put(s, -_axes @ np.array(F["at"]), _axes[:, 2], _axes[:, 0])      # from the car's frame into the filter's
    level = box(-400, 400, -400, 400, b + 1.4, b + 200)
    hx, hy, hz, hr = F["hole"]
    side = rod(hr, (hx * .9, hy * .9, hz), (hx * 1.1, hy * 1.1, hz))
    return [cut(solid, inside(flat(around(11.6), 700, 900)), side), cut(inside(well), level), inside(tube(M.BREATHER["stub"], M.BREATHER["bore"] - .1, sides=16))]


def inlet():
    """Outside and inside of the inlet, two half shells that meet in a flange, and the grooves across its top."""
    I = M.INLET
    a, b, c = I["plane"]
    turn = np.radians(I["turn"])
    along = (np.cos(turn), np.sin(turn), a * np.cos(turn) + b * np.sin(turn))
    place = lambda s: put(s, (*I["start"], a * I["start"][0] + b * I["start"][1] + c), (-a, -b, 1), along)
    blend = lambda pair, k: np.array(pair[0]) * (1 - k) + np.array(pair[1]) * k
    sheet = 1.2

    def ring(x, within):
        k = np.clip((x - 110) / 65, 0, 1)
        f, r = (np.interp(x, *np.transpose(I[side])) for side in ("front", "rear"))
        upper, lower = blend(I["sides"], k), blend(I["floor"], k)
        if within:
            upper, lower = upper + [[1.2, 0], [1.2, -.4], [.9, -1.1], [0, -sheet]], lower + [[1.2, 0], [1.1, .4], [.8, 1.0], [0, sheet]]
        else:
            upper, lower = np.array([(0, I["seam"] + 1), *upper]), np.array([(0, I["seam"] - 1), *lower])
        yz = [(d - f, z) for d, z in upper] + [(r - d, z) for d, z in upper[::-1]] + [(r - d, z) for d, z in lower] + [(d - f, z) for d, z in lower[::-1]]
        end = x == stations[-1]
        x = x + (15 if within else 0) if end else x
        return [((I["mouth"][0] - 175 + I["mouth"][1] * y if end else 0) + x, y, z) for y, z in yz]

    stations = (-35, 0, 40, 80, 110, 130, 150, 165, 175)
    g0, g1, deep = I["groove"]
    groove = lambda x, r: join(rod(r, (x, g0 + 5, 6 - deep), (x, g1 - 5, 6 - deep)), ball(r, (x, g0 + 5, 6 - deep)), ball(r, (x, g1 - 5, 6 - deep)))
    inner = cut(loft([ring(x, True) for x in stations]), *[groove(x, 6 + sheet) for x in I["grooves"]])
    return place(loft([ring(x, False) for x in stations])), place(inner), place(group(*[groove(x, 6) for x in I["grooves"]]))


def element():
    r0, r1, h = F["element"]
    z0 = F["bottom"] + 1.8
    ends = [turned([(r0, z0), (r1 - 9, z0), (r1, z0 + 2.7), (r1, z0 + 6), (r0, z0 + 6)]), turned([(r0, z0 + h - 6), (r1, z0 + h - 6), (r1, z0 + h), (r0, z0 + h)])]
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    fold = np.where(np.arange(180) % 2, r1 - 4, r1 - 13)
    ring = np.stack([fold * np.cos(a), fold * np.sin(a), np.full(180, z0 + 6)], 1)
    return [*ends, ribbon(ring, [(0, 0), (0, h - 12), (-2, h - 12), (-2, 0)])]


def wing_nuts():
    """Three studs: two plastic wing nuts, and on this car a plain nut with a ribbed washer on the third."""
    out = []
    for (x, z), wings in zip(F["wings"], F["wing_nuts"]):
        at = on_lid(x, z)[:2]
        if wings is None:
            nut = join(turned([(0, 0), (14, 0), (14.3, 1), (14.3, 3.6), (13, 4.8), (9, 4), (0, 4)]), put(hex_nut(8), (0, 0, 4)))
        else:
            turn, reach = wings
            wing = lambda s: put(prism([(s * 5, 5), (s * (reach - 2), 5), (s * reach, 7), (s * reach, 12), (s * (reach - 2), 14), (s * 5, 14)], -2.65, 2.65), (0, 0, 0), (0, -1, 0), (1, 0, 0))
            nut = join(turned([(0, 0), (14.1, 0), (14.1, 1.2), (12.8, 1.4), (12.6, 3), (9, 7), (8.8, 9.5), (0, 9.7)]), wing(-1), wing(1))
            nut = nut.rotate((0, 0, 0), (0, 0, 1), turn)
        out += [put(nut, (*at, -4.6)), rod(3.9, (*at, F["bottom"] + 1), (*at, 10))]
    return group(out)


# --- Carburettor (car's frame) ------------------------------------------------------------------------------------------
flat = lambda points, y0, y1: put(prism([(x, -z) for x, z in points], y0, y1), (0, 0, 0), UP, (1, 0, 0))      # outline of (x, z), height along y
post = lambda r, x, z, y0, y1: rod(r, (x, y0, z), (x, y1, z))
B = C["barrels"]
mx, mz = (B[0][0] + B[1][0]) / 2, B[0][1]
b0, bs, bf = C["base"]                                        # tops of manifold, spacer and flange
b1 = bf - 2.5
_stay = [(x, z) for x in (B[0][0] - C["stud"][0], B[1][0] + C["stud"][0]) for z in (mz - C["stud"][1], mz + C["stud"][1])]


def _bowl(grow=0.0, r=7.0):
    """Outline of the float bowl, wide at the barrels and narrower in front."""
    return hull([(x + np.sign(mx - x) * (r - grow), z + np.sign(1340 - z) * (r - grow), r) for x, z in C["bowl"]])


def _pad(grow=0.0):
    """Outline of the seat on the manifold."""
    return hull([(x + np.sign(mx - x) * 6, z + np.sign(mz - z) * 6, 6 + grow) for x, z in C["pad"]])


def _seam(grow=0.0):
    """Outline of the joint between body and cover."""
    r = C["bore"] / 2 + 10 + grow
    return np.vstack([hull([(*B[0], r), (*B[1], r), *[(x, z, 9 + grow) for x, z in _screws]])])


_screws = [(x + np.sign(mx - x) * 8, z - 7) for x, z in C["bowl"][:2]]


def carb_body():
    y, r = C["top"], C["bore"] / 2
    barrels = flat(hull([(*B[0], r + 7), (*B[1], r + 7)]), b1 + 18, y)
    bowl = round_off(flat(_bowl(), b1 + 16, y), 3.5, "<Y")
    rim = flat(_seam(), y - 7, y)
    web = flat(rounded(B[0][0] - 24, B[1][0] + 24, mz - 26, mz + 34, 6), b1 + 14, b1 + 40)
    front = max(z for _, z in C["bowl"])
    ribs = [box(x, x + 3, b1 + 26, y - 6, front - 2, front + 3) for x in (178, 196, 212)]
    lug = [box(222, 234, y - 18, y - 4, 1332, 1346), rod(4, (228, y - 11, 1344), (228, y - 11, 1349))]
    bores = [post(r, *b, b1 - 5, y + 5) for b in B]
    inside = flat(_bowl(-5, 4), b1 + 22, y + 1)
    vx, vy, vz = C["power_valve"]
    bowl = cut(bowl, box(vx - 21, vx + 21, vy - 30, vy + 15, vz - 16.5, vz + 20))      # room for the power valve
    return [cut(barrels, *bores), join(cut(bowl, inside), ribs, lug), cut(rim, inside, *bores), cut(web, *bores)]


def throttle_body():
    r = C["bore"] / 2
    plate = flat(hull([(x, z, 11) for x, z in _stay] + [(*b, r + 7) for b in B]), bs, bf)
    block = flat(rounded(B[0][0] - 26, B[1][0] + 26, mz - 27, mz + 28, 8), b1, b1 + 18)
    y = C["shaft_y"]
    bosses = [rod(8.5, (x, y, mz - 36), (x, y, mz + 34)) for x, _ in B]
    tools = [post(r, *b, b0, b1 + 30) for b in B] + [rod(4.6, (x, y, mz - 50), (x, y, mz + 50)) for x, _ in B] + [post(4.6, x, z, b0, bf + 10) for x, z in _stay]
    nuts = [join(put(hex_nut(8, 13, stud=6), (x, bf + 1.4, z), UP), cut(post(9.5, x, z, bf, bf + 1.4), post(4.2, x, z, bf - 1, bf + 3))) for x, z in _stay]
    a, b = (np.array(p, float) for p in M.VACUUM_HOSE[:2])
    stub = rod(2.6, tuple(a - (12, 1, 2)), tuple(a + (b - a) * .7))
    return [cut(join(plate, block, bosses), *tools), group(nuts), stub]


def carb_cover():
    y, top, r = C["top"], C["cover_top"], C["bore"] / 2
    plate = flat(_seam(), y + 1.5, y + 8)
    nx0, nx1, nz0, nz1 = C["nose"]
    front = C["bowl"][0][1]
    dome = round_off(flat(hull([(nx0 + 8, front - 7, 5), (nx1 - 8, front - 7, 5), (*B[0], r + 8), (*B[1], r + 8)]), y + 7, top), 3, ">Y")
    nose = round_off(box(nx0, nx1, *C["nose_y"], front - 14, nz1), 2)
    horn = flat(hull([(*B[0], r + 5), (*B[1], r + 5)]), y + 7, C["horn"])
    flange = flat(hull([(*B[0], r + 11), (*B[1], r + 11)]), C["horn"] - 5, C["horn"])
    bore = flat(hull([(*B[0], r + 2), (*B[1], r + 2)]), y, C["horn"] + 1)
    px, py, pz = C["plug"]
    plug = put(join(rod(11, (0, 0, 0), (0, 0, 3)), bevel(prism(polygon(6, 17), 2, 9), .8)), (px, py, pz))
    screws = [put(join(rod(4.5, (0, 0, 0), (0, 0, 4)), rod(6, (0, 0, -.5), (0, 0, .6))), (x, y + 8, z), UP) for x, z in [*_screws, (B[0][0] - 20, mz + 10), (B[1][0] + 20, mz + 10), (B[0][0] - 18, mz - 16), (B[1][0] + 18, mz - 16)]]
    inlet = tube([(nx1 - 4, py - 1, nz0 - 2), (nx1 + 12, py - 1, nz0 - 2), (nx1 + 32, py - 1, nz0 - 2)], [(0, 6.5), (.45, 6.5), (.5, 4.4), (.95, 4.4), (1, 4.8)], sides=12)
    back = tube([(B[1][0] + 16, y + 11, mz + 24), (B[1][0] + 34, y + 13, mz + 26), (B[1][0] + 48, y + 13, mz + 28)], 4.2, sides=10)
    return [cut(join(plate, dome, nose, horn, flange), bore), plug, group(screws), inlet, back]


def carb_gasket():
    y, r = C["top"], C["bore"] / 2
    return cut(flat(_seam(.5), y, y + 1.5), *[post(r + 1, *b, y - 1, y + 3) for b in B], flat(_bowl(-7, 4), y - 1, y + 3))


def base_gasket():
    slot = hull([(*B[0], C["bore"] / 2 + 1.5), (*B[1], C["bore"] / 2 + 1.5)])
    return cut(flat(_pad(), b0, bs), flat(slot, b0 - 1, bs + 1), *[post(4.4, x, z, b0 - 1, bs + 1) for x, z in _stay])


def butterflies(y, wide, open_):
    out = []
    for x, z in B:
        plate = put(rod(wide / 2, (0, 0, -.7), (0, 0, .7)), (x, y, z), (np.sin(np.radians(open_)), np.cos(np.radians(open_)), 0), (0, 0, 1))
        out.append(plate)
    return out


def throttle_shafts():
    y, (front, rear) = C["shaft_y"], C["shaft_z"]
    shafts = [rod(4.5, (x, y, rear + (0 if i == 1 else 16)), (x, y, front - 12)) for i, (x, _) in enumerate(B)]
    return [*shafts, *butterflies(y, C["bore"] - .4, 7)]


def linkage():
    """Geared sectors that open both throttles together, and the slotted lever for the cable."""
    y, rear = C["shaft_y"], C["shaft_z"][1]
    (xa, _), (xb, _) = B[1], B[0]                                # the lever sits on the shaft on the driver's side
    reach = (xa - xb) / 2
    sectors = []
    for x, middle, half in ((xa, 150, 0), (xb, 30, .5)):
        pts = [(0, 0)]
        for k in range(-6, 7):
            for f, q in ((-.3, reach - 2), (-.12, reach + 1.4), (.12, reach + 1.4), (.3, reach - 2)):
                a = np.radians(middle + 12 * (k + f + half))
                pts.append((q * np.cos(a), q * np.sin(a)))
        sectors.append(put(join(prism(pts, 0, 6), rod(9, (0, 0, 0), (0, 0, 6))), (x, y, mz - 44)))
    px, py, pz = C["slot_pin"]
    a0, r = np.degrees(np.arctan2(py - y, px - xa)), np.hypot(py - y, px - xa)
    outer = hull([(0, 0, 9), *[(r * np.cos(t), r * np.sin(t), 7) for t in np.radians(np.linspace(a0 - 112, a0 + 10, 9))]])
    slot = arc((0, 0), r + 3.4, a0 - 104, a0, 12) + arc((0, 0), r - 3.4, a0, a0 - 104, 12)
    lever = put(cut(prism(outer, 0, 3), prism(slot, -1, 4)), (xa, y, rear + 9))
    bx, by, bz = C["lever_pin"]
    stud = [ball(4.2, (bx, by, bz)), rod(2.4, (bx, by, bz), (bx, by, rear + 12)), rod(3, (px, py, pz - 5), (px, py, pz + 9)), prism(hull([(bx, by, 5), (px, py, 5), (xa - 8, y, 6)]), rear + 11.5, rear + 13.5)]
    nut = put(hex_nut(8, 12, stud=4), (xa, y, rear + 9), (0, 0, -1), (0, 1, 0))
    nut2 = put(hex_nut(8, 12, stud=3), (xb, y, mz - 44), (0, 0, -1), (0, 1, 0))
    sx, sy, _ = C["idle_screw"]
    arm = put(prism(hull([(0, 0, 8), (sx - xa, sy - y + 2, 6)]), 0, 2.5), (xa, y, mz - 38.5))
    link = box(172, 195, py - 2, py + 9, pz + 9, pz + 12)
    return [*sectors, lever, group(stud), nut, nut2, arm, link]


def idle_screws():
    screw = lambda n: join(cut(rod(4.6, (0, 0, 0), (0, 0, 6)), box(-5, 5, -.7, .7, 4, 7)), rod(2.4, (0, 0, -n), (0, 0, .5)))
    coil = lambda n: tube([(3.6 * np.cos(a), 3.6 * np.sin(a), -a / (2 * np.pi) * n / 5) for a in np.linspace(0, 10 * np.pi, 61)], .6, sides=5, bend=24)
    out = []
    for at, d in ((C["idle_screw"], (0, .25, -1)), (C["mixture_screw"], (-1, 0, 0))):
        out += [put(screw(22), at, d), put(coil(15), at, d)]
    return out


def power_valve():
    """Triangular cover at the front, only on the 2.3 SP from 1982."""
    x, y, z = C["power_valve"]
    ends = [(-12.5, 7.0), (0.5, -17.0), (13.5, 7.5)]
    cover = round_off(prism(hull([(0, 0, 12), *[(a, b, 6) for a, b in ends]]), 0, 7), 1.5, ">Z")
    body = prism(hull([(0, 0, 13), *[(a, b, 6.5) for a, b in ends]]), -16, -.8)
    cap = rod(10, (0, 0, 6), (0, 0, 11))
    screws = [put(cut(rod(4.4, (0, 0, 0), (0, 0, 4)), box(-5, 5, -.6, .6, 2.5, 5)), (a, b, 7)) for a, b in ends]
    return [put(s, (x, y, z)) for s in (cover, body, cap, group(screws))]


def accelerator_pump():
    """On the passenger's side: a cover over its diaphragm, a lever on a pin in the cover's ear, and the rod with nut and spring that pulls it."""
    x, y, z = C["pump"]
    px, py = C["pump_pin"]
    cover = join(prism(rounded(-14, 14, -16, 16, 4), 0, 2.4), prism(rounded(-11.5, 11.5, -11, 15, 4), 2.4, 4.6), turned([(0, 4), (10.5, 4), (9.5, 8), (8.2, 13), (7, 17), (4.5, 18.4), (0, 18.7)]).translate((0, 5.2, 0)))
    screws = [rod(2.6, (a, b, 2), (a, b, 5)) for a in (-11, 11) for b in (-13, 13)]
    ear = lambda s: prism(hull([(px, py, 4.5), (px + 6, py, 4.5)]), *sorted((z + s * 3, z + s * 6)))
    lever = prism(C["pump_lever"], z - 2.5, z + 2.5)
    q, (r0, r1, r2, r3) = C["pump_rod"]
    nut = put(prism(polygon(6, 5), 0, r1 - r0), (r0, q, z), (1, 0, 0))
    spring = tube([(r2 + (r3 - r2) * t / (8 * np.pi), q + 3.6 * np.cos(t), z + 3.6 * np.sin(t)) for t in np.linspace(0, 8 * np.pi, 49)], .6, sides=5, bend=24)
    return [put(join(cover, screws), (x, y, z), (-1, 0, 0), (0, 0, 1)), join(ear(-1), ear(1), rod(1.9, (px, py, z - 7), (px, py, z + 7)), lever), join(nut, rod(1.8, (r0, q, z), (r3 + 3, q, z))), spring, box(x, x + 12, y - 16, y + 16, z - 14, z + 14)]


def choke_plates():
    y = C["horn"] - 16
    shaft = rod(3, (B[0][0] - 24, y, mz), (B[1][0] + 24, y, mz))
    plates = [box(x - C["bore"] / 2 + 1, x + C["bore"] / 2 - 1, y - .8, y + .8, mz - C["bore"] / 2 + 1, mz + C["bore"] / 2 - 1).rotate((0, y, mz), (1, y, mz), -72) for x, _ in B]
    return [shaft, *plates]


def choke_housing():
    """Automatic choke, warmed by coolant that runs through its cover. Its axis points to the rear."""
    x, y, z = base = np.array(C["choke"])
    r, far = C["choke_r"], C["choke_ear"]
    turn = np.radians((90, 210, 330))                            # one ear towards the driver's side
    cover = turned([(0, 0), (r + 2, 0), (r + 2, 2.5), (r, 3), (r, 9), (r * .92, 15), (r * .72, 20), (r * .4, 22.5), (0, 23)])
    ears = lambda a, b: [prism(hull([(far * np.cos(t), far * np.sin(t), 5), (12 * np.cos(t), 12 * np.sin(t), 9)]), a, b) for t in turn]
    screws = [put(cut(rod(4, (0, 0, 0), (0, 0, 3)), box(-5, 5, -.6, .6, 2, 4)), (far * np.cos(t), far * np.sin(t), 3)) for t in turn]
    bowl = turned([(0, -34), (r - 4, -34), (r + .8, -30), (r + .8, -5), (r + 2, -3), (r + 2, -.6), (0, -.6)])
    back = lambda s: put(s, base, (0, 0, -1), (0, 1, 0))
    necks = [tube(path, [(0, 8.5), (.8, 8.5), (.9, 9.6), (1, 8.6)], sides=14, bend=9) for path in C["choke_necks"]]
    arm = box(x + 10, B[0][0] + 2, y - 13, y + 13, z + 13, mz - 22)      # to the carburettor's body
    return [back(join(cover, ears(0, 3))), back(group(screws)), back(join(bowl, ears(-4, -.6))), *necks, arm]


def throttle_cable():
    """Accelerator cable: socket on the lever's ball, sleeve, spring, then its sheath round to the holder and back to the bulkhead."""
    T = M.THROTTLE_CABLE
    p = [np.array(q, float) for q in T["end"]]
    along = lambda s: np.array([np.interp(s, np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(p, p[1:])])], [q[i] for q in p]) for i in range(3)])
    socket = tube([p[0] + (p[0] - p[1]) * .16, *[along(s) for s in (6, 16, 30, 44, 54)]], [(0, 5.5), (.08, 7), (.34, 7), (.36, 8), (.95, 8), (1, 6.5)], sides=12)
    d = (p[3] - p[2]) / np.linalg.norm(p[3] - p[2])
    side = np.cross(d, (0, 0, 1)) / np.linalg.norm(np.cross(d, (0, 0, 1)))
    turns = 15
    spring = tube([along(52 + 54 * t) + 8.2 * (np.cos(2 * np.pi * turns * t) * side + np.sin(2 * np.pi * turns * t) * np.cross(d, side)) for t in np.linspace(0, 1, turns * 9)], .75, sides=5, bend=30)
    sheath = tube([p[2], p[3], *T["loop"], *T["sheath"]], 2.8, sides=8, bend=10)
    x, y, z = T["holder"]
    holder = join(box(x - 9, x + 9, y - 18, y + 12, z - 4, z - 1.5), rod(4.6, (x, y, z - 1.5), (x, y, z + 2)), rod(5, (262, 667, z - 9), (262, 667, z + 4)))
    a, b = (np.array(q, float) for q in T["sheath"][:-3:-1])
    flange = put(join(prism(hull([(0, 0, 8), (0, 18, 6)]), -2, 1.5), rod(5.4, (0, 0, 0), (0, 0, 16)), rod(4, (0, 18, 1), (0, 18, 4.5))), a, tuple(b - a), (1, 0, 0))
    return [socket, spring, sheath, holder, flange]


# --- Intake manifold (engine's frame) -----------------------------------------------------------------------------------------
I = M.INTAKE


def _flange(k, grow=0.0):
    """Outline round a port and its two bolts, as (z, y)."""
    bolts = I["bolts"]
    nose = [(I["nose"][1], I["nose"][0], 12 + grow)] if k == 0 else []
    return hull([(I["ports"][k], I["port_y"], 32 + grow)] + [(z, y, 11 + grow) for y, z in bolts[2 * k:2 * k + 2]] + nose)


def manifold():
    x0, t = I["face"] + .8, I["flange"]
    across = lambda s: put(s.mirror("YZ"), (x0, 0, 0), (1, 0, 0), (0, 0, -1))        # drawn in (z, y), standing on the head
    openings = [rod(20, (z, I["port_y"], -1), (z, I["port_y"], t + 1)) for z in I["ports"]]
    flange = across(cut(join([prism(_flange(k), 0, t) for k in range(4)] + [prism([(I["ports"][3], 250), (I["ports"][0], 250), (I["ports"][0], 280), (I["ports"][3], 280)], 0, t - 1.5)]), *openings))
    r = I["runner"]
    runners = [tube([(x0 + q, I["port_y"], z) for q in (8, 9, 10)] + list(path), [(0, r + 3), (.12, r + 1), (.4, r), (1, r - 1)], sides=18, bend=7) for z, path in zip(I["ports"], I["runners"])]
    for runner in runners:                                       # they lean; what would reach through the flange is cut off inside it
        runner.points[:, 0] = np.maximum(runner.points[:, 0], x0 + 6)
    box_ = flat(rounded(B[0][0] - 34, B[1][0] + 34, mz - 48, mz + 48, 14), b0 - 54, b0 - 6)
    pad_ = flat(_pad(1), b0 - 8, b0)
    throat = [post(C["bore"] / 2 + 1, *b, b0 - 30, b0 + 1) for b in B]
    ribs = [box(x, x + 4, b0 - 30, b0 - 7, mz + 40, mz + 50) for x in (188, 206, 224)]
    turn, shift = M.AXES, -M.AXES @ M.ORIGIN
    plenum = put(cut(join(round_off(box_, 8, "<Y"), pad_, ribs), *throat), shift, turn[:, 2], turn[:, 0])
    x, y, (z, _, _) = I["stud"]
    boss = join(cone(10, 13, (x, y, z), (x, y + 6, z + 24)), rod(3.2, (x, y + 9, z + 3), (x + 1, y + 17, z + 34)))      # with a rib on top, on the last runner
    return [flange, plenum, *runners, boss]


def manifold_fittings():
    """Hexagon with the pipe for the brake servo's hose, and the pipe for the crankcase ventilation (car's frame)."""
    a, b, c = (np.array(p, float) for p in M.SERVO_STUB)
    d = (c - a) / np.linalg.norm(c - a)
    servo = join(put(prism(polygon(6, 17), 0, 9), a, d), put(join(rod(6.4, (0, 0, 8), (0, 0, 40)), rod(7.6, (0, 0, 34), (0, 0, 37))), a, d))
    end = np.array(W["upper"][-1], float)
    vent = tube([(248, 631, 1243), (266, 631, 1241), (281, 634, 1238), end - (1, 13, 0), end + (0, 6, 0)], 6.2, sides=12, bend=8)
    return [servo, vent]


def manifold_bolts():
    x = I["face"] + .8 + I["flange"]
    out = [put(hex_bolt(8, 26, 13), (x + (0 if k else M.LIFTING_EYE["thick"]), y, z), (1, 0, 0)) for k, (y, z) in enumerate(I["bolts"])]
    sx, sy, (_, nut, tip) = I["stud"]
    return group(out + [rod(4, (sx, sy, nut + 12), (sx, sy, tip)), put(hex_nut(8, 13), (sx, sy, nut), (0, 0, -1))])


def lifting_eye():
    """Plate under the manifold's first bolt, by which the engine is lifted out."""
    E = M.LIFTING_EYE
    y, z = I["bolts"][0]
    zc, yc, a, b = E["hole"]
    hole = [(zc + a * np.cos(t), yc + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 28, endpoint=False)]
    foot = prism(hull([(z, y, 11), (146, 303, 14)]), 0, E["thick"])
    plate = cut(join(prism(E["outline"], 0, E["thick"]), foot), prism(hole, -1, 6), rod(4.6, (z, y, -1), (z, y, 6)))
    return put(plate.mirror("YZ"), (I["face"] + .8 + I["flange"], 0, 0), (1, 0, 0), (0, 0, -1))


def manifold_gasket():
    bolts = I["bolts"]
    sheet = join([prism(_flange(k, .3), .05, .75) for k in range(4)] + [prism([(I["ports"][3], 250), (I["ports"][0], 250), (I["ports"][0], 280), (I["ports"][3], 280)], .05, .75)])
    sheet = cut(sheet, *[rod(20, (z, I["port_y"], -1), (z, I["port_y"], 2)) for z in I["ports"]], *[rod(4.6, (z, y, -1), (z, y, 2)) for y, z in bolts])
    return put(sheet.mirror("YZ"), (I["face"], 0, 0), (1, 0, 0), (0, 0, -1))


# --- Fuel pump (engine's frame) ----------------------------------------------------------------------------------------------------
P = M.FUEL_PUMP


def fuel_pump():
    """It hangs straight down: cup, valve body, diaphragm between two flanges, housing with its post, and the neck to the engine's side."""
    (up, r), (low, rc), rim, floor = P["plate"], P["cup"], P["rim_r"], P["bottom"]
    x, y, z = P["rim"]
    body = turned([(0, -floor), (rc - 4.5, -floor), (rc - 1.6, 1.2 - floor), (rc - .3, -low), (rc + .8, -5), (rim, -4), (rim, 0), (rim + .7, .2), (rim + .7, 1.8), (33.5, 2), (33.5, 8), (30.5, 10), (30.5, up - 6), (r - 2.4, up - 5), (r - 2.4, up - 1),
                   (r, up - .8), (r, up + 4.2), (r - 2, up + 5), (33, up + 7), (30.5, up + 13), (25.5, up + 19), (16.5, up + 25), (13.5, up + 31), (10.5, up + 55), (8, up + 57), (0, up + 57)])
    holes = [(hx - x, z - hz) for hx, hz in P["holes"]]
    body = cut(body, [rod(9, (hx, hy, -floor - 1), (hx, hy, 1.2 - floor)) for hx, hy in holes], [rod(6, (hx, hy, -floor - 1), (hx, hy, 9 - floor)) for hx, hy in holes])
    q, first = P["screws"]
    heads = [rod(4.4, (hx, hy, 5 - floor), (hx, hy, 10 - floor)) for hx, hy in holes] + [rod(4.4, (q * np.cos(t), -q * np.sin(t), up - 8), (q * np.cos(t), -q * np.sin(t), up - 4)) for t in np.radians(first + np.arange(0, 360, 60))]
    fx, fy, fz = P["flange"]
    ahead, ear = np.array([x - fx - 9, fz - z, 0]), P["ears"]                                 # from the flange to the post, which stands a little further back
    back, foot = -np.linalg.norm(ahead), fy - y
    ahead /= -back
    neck = [prism([(back, foot - 14), (max(back + 3, -34), up + 5), (0, up + 5), (0, up + 53), (-22, up + 53), (back, foot + 24)], -11.5, 11.5)]
    neck = [put(n, (0, 0, 0), (ahead[1], -ahead[0], 0), ahead) for n in neck]
    plate = prism(hull([(0, -30, 10), (-ear, 0, 9), (ear, 0, 9), (0, 9, 9)]), 0, 10)
    plate = cut(plate, *[rod(4.6, (k, 0, -1), (k, 0, 11)) for k in (-ear, ear)], prism(hull([(0, -23, 10), (0, 5, 10)]), -1, 7))
    return join(put(join(body, heads, neck), (x, y, z), UP, (1, 0, 0)), put(plate, (fx, fy, fz), (1, 0, 0), (0, 0, 1)))


def fuel_pump_details():
    x, y, z = P["rim"]
    fx, fy, fz = P["flange"]
    pipes = []
    for end, before, s in zip(P["pipes"], ((1, 11, 3), (8.5, 5.5, -13)), (-1, 1)):
        end = np.array(end)
        pipes.append(tube([(x - 6, y + 15, z + s * 26), (x - 12, y + 10, z + s * 38) if s > 0 else (x - 6, y + 12, z - 38), end + before, end], [(0, 7.5), (.3, 7.5), (.36, 4.3), (1, 4.6)], sides=10))
    lever = prism(P["lever"], *P["lever_z"])
    return [*pipes, lever, group([put(hex_bolt(8, 26, 13), (fx + 10, fy, fz + k), (1, 0, 0)) for k in (-P["ears"], P["ears"])])]


def fuel_hose():
    """From the filter up to the carburettor's inlet."""
    end = np.array([C["nose"][1] + 12, C["plug"][1] - 1, C["nose"][2] - 2], float)
    path = [*M.FUEL_HOSE, end]
    clamp = tube([end + [3, 0, 0], end + [12, 1, 1]], 8.2, sides=16)
    screw = put(join(rod(4, (0, 0, -6), (0, 0, 6)), prism(polygon(6, 8), 6, 11)), end + [8, 9, 0], (0, .3, 1))
    return [tube(path, M.FUEL_HOSE_R, sides=12), clamp, screw]


# --- Crankcase ventilation ------------------------------------------------------------------------------------------------------------
W = M.VENT
_n = np.array(W["axis"]) / np.linalg.norm(W["axis"])
_valve = lambda s: np.array(W["valve"]) + _n * s                # a point on the valve's axis


def _separator():
    """Where the separator stands, its upright axis, the way its outlet lies, and the outlet's mouth."""
    s, up = W["separator"], np.array(M.DISTRIBUTOR["axis"]) / np.linalg.norm(M.DISTRIBUTOR["axis"])
    out = np.array([up[1], -up[0], 0]) / np.hypot(*up[:2])
    ahead = np.cross(out, up)
    turn = np.radians(s["turn"])
    along = np.cos(turn) * out + np.sin(turn) * ahead * np.sign(ahead[2])
    at = np.array(s["at"])
    return at, up, along, at + along * s["long"] + up * (2 + s["deep"] + s["outlet"])


def oil_separator():
    """A long flat can: the stub under its deep end sits in the block, the hose goes on top of the other."""
    s = W["separator"]
    half, long, deep = s["wide"] / 2, s["long"], s["deep"]
    top = 2 + deep
    can = prism(hull([(0, 0, half), (long, 0, half)]), 2, top - 9)
    under = put(prism([(half, 0), (long + half + 5, 0), (long + half + 5, 2 + deep - s["shallow"])], -half - 5, half + 5), (0, 0, 0), (0, -1, 0), (1, 0, 0))
    lid = join(prism(hull([(0, 0, half + 1.3), (long, 0, half + 1.3)]), top - 11, top - 9), round_off(prism(hull([(0, 0, half), (long, 0, half)]), top - 9, top), 3, ">Z"))
    outlet = pipe(s["outlet_r"], s["outlet_r"] - 1.5, (long, 0, top - 1), (long, 0, top + s["outlet"]))
    at, up, along, _ = _separator()
    return [put(join(cut(can, under), lid, rod(s["stub_r"], (0, 0, -16), (0, 0, 3)), outlet), at, up, along)]


def pcv_valve():
    r, (low, high) = W["valve_r"], W["green"]
    return put(turned([(0, -30), (9.6, -30), (9.6, low), (r, low), (r, high), (6, high + .8), (5.4, high + 18), (0, high + 18)]), _valve(0), _n)


def pcv_hose_lower():
    _, up, _, mouth = _separator()
    low, _ = W["green"]
    return [tube([_valve(low), _valve(low - 14), *W["lower"], *M.to_car([mouth + 10 * up, mouth - 6 * up, mouth - 14 * up])], W["lower_r"], sides=16, bend=9, bore=10.2)]


def pcv_hose_upper():
    _, high = W["green"]
    return [tube([_valve(high + 1), _valve(high + 14), *W["upper"]], W["upper_r"], sides=14, bend=9, bore=5.6)]


def pcv_clamps():
    """Wing screw clamp on the large hose, worm drive clamps on the small one."""
    low, high = W["green"]
    band = lambda at, d, r, wide: put(cut(rod(r + 1, (0, 0, -wide / 2), (0, 0, wide / 2)), rod(r + .05, (0, 0, -wide), (0, 0, wide))), at, tuple(d))
    big = _valve(low - 12)
    (a, b), (c, d) = ([np.array(p, float) for p in W[k]] for k in ("wing", "screw"))
    wing = [rod(1.4, tuple(a), tuple(b + (b - a) * .4)), rod(3.4, tuple(c - (d - c) * .2), tuple(d)), put(prism(polygon(6, 9), 0, 4), d, d - c), rod(1.4, tuple((a + b) / 2), tuple((c + d) / 2))]
    up, down = _valve(high + 8), np.array(W["upper"][-1], float) + (0, 5, 0)
    box_ = lambda at, d, r, away: put(box(r - .5, r + 6, -8, 8, -4.5, 4.5), at, tuple(d), away)
    return [band(big, _n, W["lower_r"], 11), *wing, band(up, _n, W["upper_r"], 9), box_(up, _n, W["upper_r"], (0, .2, 1)), band(down, UP, W["upper_r"], 9)]


def breather_hose():
    """Leads from the air filter towards the oil filler cap; on this car it hangs loose, its end open."""
    H = M.BREATHER
    return tube(H["path"], H["r"], sides=18, bore=H["bore"])


CARBS = [(268, "86")]
PARTS = [
    Part("air-filter-lid", "Air filter lid", "Tapa de filtro de aire", lid, "blue painted steel", "scan", "fitted to the scan, 1 mm off on 2300 faces", (0, 520, 0), 2, [(277, "1")], frame="car", place=LID),
    Part("air-filter-wing-nuts", "Air filter nuts: two wing nuts and a hexagon nut", "Mariposas y tuerca de filtro de aire", wing_nuts, "black plastic", "scan", "places from the scan, shapes from photos 151122, 161601 and 151120. The third wing nut is missing on this car, a hexagon nut on a ribbed washer sits in its place", (0, 640, 0), 1, [(277, "14")], frame="car", place=LID),
    Part("air-filter-element", "Air filter element", "Elemento de filtro de aire", element, "paper", "catalogue", "314 x 253 x 62 mm: Wega WR-400, listed for this car; 5 mm lower here, squeezed by the lid", (0, 440, 0), 3, [(277, "11")], frame="car", place=LID),
    Part("air-filter-housing", "Air filter housing with inlet", "Carcasa de filtro de aire", housing, "blue painted steel", "scan", "side and inlet from the scan, 2 mm off, lower edge measured in six photos; its floor from photo 162006, 3 mm", (0, 340, 0), 4, [(277, "1")], frame="car", place=LID),
    Part("carburettor-cover", "Carburettor cover with air horn", "Tapa de cuba de carburador", carb_cover, "zinc casting", "scan", "seam, nose and plug measured in photos 162003 and 162006, 2 to 3 mm off; the rest from the drawing", (60, 250, 0), 6, [(268, "84")], "car"),
    Part("carburettor-cover-gasket", "Carburettor cover gasket", "Junta de cuerpo principal de carburador", carb_gasket, "gasket", "drawing", "outline of the cover", (60, 215, 0), 7, [(268, "21")], "car"),
    Part("carburettor-body", "Carburettor main body with float bowl", "Cuerpo principal y cuba de carburador", carb_body, "zinc casting", "scan", "Solex type for the 2.3 SP; front and battery side measured, the rest from the drawing", (60, 170, 0), 9, CARBS, "car"),
    Part("carburettor-throttle-body", "Carburettor base with throttle bores", "Base de mariposas de carburador", throttle_body, "zinc casting", "drawing", "cast in one with the main body, shown apart; height and two studs measured, 2 to 5 mm off", (60, 110, 0), 12, CARBS, "car"),
    Part("throttle-valves", "Throttle shafts and valves", "Ejes y mariposas de aceleración", throttle_shafts, "steel", "scan", "the shaft on the driver's side measured in two photos, 1 mm off; the other one estimated", (60, 70, -100), 11, [(268, "23"), (268, "25"), (268, "26")], "car"),
    Part("throttle-linkage", "Throttle linkage with geared sectors", "Mando y engranajes de aceleración", linkage, "steel", "scan", "lever, slot and ball stud measured in two photos, 1 to 2 mm off", (60, 90, -190), 8, [(268, "24"), (268, "28"), (268, "91")], "car"),
    Part("carburettor-idle-screws", "Idle speed screw and mixture screw", "Tornillos de ralentí y de mezcla", idle_screws, "brass", "scan", "idle speed screw measured in two photos, 1 mm off; the mixture screw is not seen in any photo, its place is estimated", (60, 90, 120), 8, [(268, "15"), (268, "31")], "car"),
    Part("carburettor-power-valve", "Power valve", "Válvula de potencia de carburador", power_valve, "zinc casting", "scan", "screws measured in three photos, 2 mm off", (60, 140, 190), 7, [(268, "112")], "car"),
    Part("carburettor-accelerator-pump", "Accelerator pump", "Bomba de aceleración (pique)", accelerator_pump, "zinc casting", "scan", "cover, lever and rod with its nut and spring measured in photo 162006, 1 mm off across it, 10 mm in depth", (-90, 170, 60), 7, [(268, "85")], "car"),
    Part("automatic-choke", "Automatic choke, heated by coolant, with its valves", "Cebador automático con cámara de agua y mariposas", lambda: [*choke_housing(), *choke_plates()], "zinc casting", "scan", "water cover, one ear and both necks measured in two to three photos, 1 to 5 mm off; the housing behind it from the drawing", (-120, 190, -130), 6, [(274, "1"), (274, "5"), (268, "2")], "car"),
    Part("throttle-cable", "Accelerator cable, engine side", "Cable de acelerador, lado motor", throttle_cable, "black plastic", "scan", "its end with sleeve and spring measured in four photos, its sheath from the bulkhead to the holder in three, 1 to 2 mm off; the loop between them is hidden", (60, 150, -260), 5, [(141, "1")], "car"),
    Part("carburettor-base-gasket", "Spacer between carburettor and manifold", "Separador de carburador a múltiple", base_gasket, "dark red plastic", "scan", "height and front edge measured in photos 162003 and 162006, 2 mm off; rear edge estimated", (60, 60, 0), 13, [(268, "2.10"), (247, "39")], "car"),
    Part("intake-manifold", "Intake manifold (82BR-9425-B cast in)", "Múltiple de admisión", manifold, "cast aluminium", "scan", "front and rear runner fitted in two and four photos, 1 to 4 mm off, five bolts and the pad measured; the middle runners from the drawing, underside estimated", (150, 20, 0), 14, [(247, "26")]),
    Part("intake-manifold-fittings", "Vacuum fittings on the intake manifold", "Conexiones de vacío en múltiple de admisión", manifold_fittings, "steel", "scan", "seen in photos 162000 and 162003, 2 to 5 mm off; shape estimated", (240, 20, 0), 13, [], "car"),
    Part("engine-lifting-eye", "Engine lifting eye", "Placa de izaje de motor", lifting_eye, "black painted steel", "scan", "lower half measured in photo 161658, 2 mm off; its top hidden under the air filter", (300, 160, 0), 12, [(247, "13")]),
    Part("intake-manifold-bolts", "Intake manifold bolts", "Tornillos de múltiple de admisión", manifold_bolts, "steel", "catalogue", "eight M8, catalogue p. 249; five and the rear stud measured, 1 to 5 mm off", (260, 40, 0), 13, [(247, "28")]),
    Part("intake-manifold-gasket", "Intake manifold gasket", "Junta de múltiple de admisión", manifold_gasket, "gasket", "drawing", "outline of the ports", (70, 10, 0), 15, [(247, "27")]),
    Part("fuel-pump", "Mechanical fuel pump", "Bomba de combustible mecánica", lambda: [fuel_pump(), *fuel_pump_details()], "zinc casting", "scan", "cup, rims and screws measured in four photos from underneath, 1 to 2 mm off against each other, 3 mm in the car; housing and flange from the drawing on p. 261", (240, -80, 60), 6, [(261, "1")]),
    Part("fuel-hose", "Fuel hose from filter to carburettor", "Manguera de filtro a carburador", fuel_hose, "rubber", "scan", "measured in nine photos, 1 to 2 mm off", (260, 200, 60), 4, [(261, "20")], "car"),
    Part("oil-separator", "Crankcase oil separator", "Separador de aceite", oil_separator, "black painted steel", "estimated", "hidden on this car; shape from catalogue p. 279, its socket in the block from manual p. 115, fig. 99, 15 mm; turned so that the measured hose meets its outlet", (220, -20, -60), 16, [(279, "3")]),
    Part("pcv-valve", "Crankcase ventilation valve (PCV)", "Válvula de ventilación de cárter", pcv_valve, "green plastic", "scan", "axis and diameter fitted in four photos, 0.5 mm off; ends hidden in the hoses", (260, 130, -80), 15, [(279, "4")], "car"),
    Part("pcv-hose-lower", "Crankcase ventilation hose, oil separator to valve", "Manguera de venteo de cárter, separador a válvula", pcv_hose_lower, "rubber", "scan", "measured on both its edges in four photos, 0.5 mm off; its last 8 cm are hidden", (300, 120, -80), 15, [(279, "5")], "car"),
    Part("pcv-hose-upper", "Crankcase ventilation hose, valve to intake manifold", "Manguera de venteo de cárter, válvula a múltiple de admisión", pcv_hose_upper, "rubber", "scan", "measured in two photos, 1 to 3 mm off", (300, 200, -80), 15, [(279, "6")], "car"),
    Part("pcv-hose-clamps", "Clamps of the crankcase ventilation hoses", "Abrazaderas de ventilación de cárter", pcv_clamps, "steel", "scan", "seen in photos 162000 and 162003, 1 to 2 mm off", (330, 130, -80), 14, [], "car"),
    Part("breather-hose", "Breather hose, hangs loose on this car", "Manguera de respiradero, suelta en este auto", breather_hose, "rubber", "scan", "measured in three photos, 0.5 mm off; its last centimetres under the air filter hidden", (-40, 300, 120), 5, [(279, "7")], "car"),
]
