"""The five-speed gearbox (Ford type 9), its shift mechanism and its mount.

Frame: x to the passenger's side, y up, z backwards from the block's rear face, along the crankshaft's line.
The parts stand in neutral. Teeth that belong together mesh in this position, also when the crankshaft turns from here.
"""
import cadquery as cq
import numpy as np
from manifold3d import CrossSection

import measurements as M
from shapes import (around, ball, bolt, both, box, cut, cylinder, disc, dogs, eased, gear, hexagon, inset, loft, outline, prism, put, rod, smooth_path, solid,
                    splined, swept, tube, turned, union)

S, C, W = M.S, M.CENTRES, M.WALL
LAY = (0, -C, 0)
RAIL = (0, M.RAIL_UP, 0)
END = M.BELL + M.CASE
BIG, SMALL = 27.5, 25.7          # dog teeth of 3rd, 4th and 5th: outer and inner radius
BIG12, SMALL12 = 34.0, 32.0      # dog teeth of 1st and 2nd


def _teeth(pair, on_main, z0, z1):
    """One gear of a pair, meshing with the other one across the line between the shafts."""
    main, lay = M.TEETH[pair]
    helix, shift = M.HELIX[pair], M.SHIFT[pair]
    if on_main:
        return gear(main, M.module(pair), z0, z1, -helix, shift, -90 + 180 / main)
    return gear(lay, M.module(pair), z0, z1, helix, -shift, 90)


def _loose(pair, name, ring, side, bore, big=BIG, small=SMALL, count=33):
    """A gear that turns freely on the main shaft: teeth, dog teeth and a cone. side: -1 if the sleeve is in front of it."""
    z0, z1 = S["gear " + name]
    d0, d1 = S["dogs " + name]
    r0, r1 = S["ring " + ring]
    cone = [(big - 2.6, d1), (big - 4.2, r1 - .3)] if side > 0 else [(big - 4.2, r0 + .3), (big - 2.6, d0)]
    body = union([_teeth(pair, True, z0, z1), dogs(count, big, small, d0, d1, side), cylinder(small - 1, min(d0, z0), max(d1, z1), 40),
                  turned([(0, cone[0][1]), cone[0], cone[1], (0, cone[1][1])], 40)])
    return body - cylinder(bore, z0 - 40, z1 + 40, 40)


def input_shaft():
    z0, z1 = S["input gear"]
    a, b = S["input bearing"]
    body = union([
        turned([(0, M.INPUT_TIP), (M.PILOT_D / 2 - .8, M.INPUT_TIP), (M.PILOT_D / 2, M.INPUT_TIP + 1), (M.PILOT_D / 2, 13), (10.6, 16), (10.6, 42), (0, 42)], 28),
        splined(M.SPLINES, M.SPLINE_D / 2, M.SPLINE_D / 2 - 1.4, 40, 98),
        turned([(0, 96), (11.8, 96), (11.8, a - 14), (M.INPUT_SEAL[0] / 2, a - 13), (M.INPUT_SEAL[0] / 2, a - 2), (M.BEARINGS["input"][0] / 2, a - 1), (M.BEARINGS["input"][0] / 2, b), (22, b), (22, z0 + 1), (0, z0 + 1)], 36),
        _teeth("input", True, z0, z1),
        dogs(33, BIG, SMALL, *S["dogs 4"], 1), cylinder(SMALL - 1, z1 - 4, S["dogs 4"][1], 40),
        turned([(0, S["dogs 4"][1]), (BIG - 2.6, S["dogs 4"][1]), (BIG - 4.2, S["ring 4"][1] - .3), (0, S["ring 4"][1] - .3)], 40)])
    return body - cylinder(12.2, 195, 220, 28)


def main_shaft():
    r = M.MAIN_D / 2
    hub34, hub12 = S["sleeve 34"], S["sleeve 12"]
    spigot = union([cylinder(8.2, 197, 219, 24), *around(rod(1.9, (10.2, 0, 199), (10.2, 0, 213), 6), 14), tube(12.1, 11.6, 199, 213, 28)])
    shaft = turned([(0, 217.4), (13.4, 217.4), (13.4, 246), (r, 246), (r, 271), (18.5, 271), (18.5, 302), (20, 302), (20, 334), (18, 334), (18, 364),
                    (M.BEARINGS["main"][0] / 2, 364), (M.BEARINGS["main"][0] / 2, 389), (14.4, 389), (14.4, S["output splines"][0]), (0, S["output splines"][0])], 40)
    hubs = [_hub(*hub34, BIG, SMALL, 33, 13), _hub(*hub12, BIG12, SMALL12, 39, 19)]
    a, b = S["spacer"]
    collar = tube(23, 14.8, a, b, 40)
    speedo = gear(9, 3.6, *S["speedo"], helix=48, bevel=0, points=2, layers=5)
    z0, z1 = S["output splines"]
    return union([spigot, shaft, *hubs, collar, speedo, splined(M.OUTPUT_SPLINES, M.OUTPUT_D / 2, M.OUTPUT_D / 2 - 1.3, z0 - 1, z1)])


def _hub(a, b, big, small, count, inner):
    """The splined hub of a synchroniser with its three spring-loaded inserts."""
    m = (a + b) / 2
    web = turned([(inner, m - 9), (inner + 5, m - 9), (inner + 6, m - 3), (small - 4, m - 3), (small - 4, m - 8.5), (small - 1, m - 8.5),
                  (small - 1, m + 8.5), (small - 4, m + 8.5), (small - 4, m + 3), (inner + 6, m + 3), (inner + 5, m + 9), (inner, m + 9)], 40)
    rim = splined(count, big - .25, small - .25, m - 8.5, m + 8.5) - cylinder(small - 4, m - 10, m + 10, 40)
    return union([web, rim, *around(box(small - 5, small - .1, -4, 4, m - 8.2, m + 8.2), 3, 90)])


def fifth_gear():
    """The loose fifth gear carries its own synchroniser hub, which locks it to the cone behind it."""
    a, b = S["gear 5"]
    s0, s1 = S["sleeve 5"]
    body = union([_teeth("5", True, a, b), cylinder(19, b - 2, s1 - 4, 40), _hub(s0, s1, BIG, SMALL, 33, 17)])
    return body - cylinder(14.6, a - 5, s1 + 5, 40)


def fifth_cone():
    """Splined to the main shaft: fifth gear drives the car once the sleeve has slid over these dog teeth."""
    r0, r1 = S["ring 5"]
    d0, d1 = S["dogs 5"]
    end = S["cone 5"][1]
    body = union([turned([(14.5, r0 + .3), (BIG - 4.2, r0 + .3), (BIG - 2.6, d0), (SMALL - 1, d0), (SMALL - 1, d1), (20, d1 + 1), (20, end - 5), (18.5, end - 4), (18.5, end - 1.6), (20, end - 1), (20, end), (14.5, end)], 44),
                  dogs(33, BIG, SMALL, d0, d1, -1) - cylinder(SMALL - 2, d0 - 1, d1 + 1, 40)])
    return body


def sleeve(name, big=BIG, small=SMALL, count=33, outer=36.0):
    """The sliding sleeve of a synchroniser, with splines inside and a groove for the fork."""
    a, b = S["sleeve " + name]
    middle = M.FORK_AT[name]
    body = turned([(big - 3, a), (outer - 1, a), (outer, a + 1), (outer, middle - 4), (outer - 4.2, middle - 4), (outer - 4.2, middle + 4),
                   (outer, middle + 4), (outer, b - 1), (outer - 1, b), (big - 3, b)], 56)
    if name == "12":
        to_idler = np.degrees(np.arctan2(*M.idler_centre()[::-1]))
        lay_way = np.degrees(np.arctan2(M.idler_centre()[1] + C, M.idler_centre()[0]))
        idler_phase = lay_way + 180 + 180 / M.IDLER
        step = 360 / M.IDLER
        off = (idler_phase - (to_idler + 180) + step / 2) % step - step / 2
        phase = to_idler + 180 / M.TEETH["R"][0] - off * M.IDLER / M.TEETH["R"][0]
        body += gear(M.TEETH["R"][0], M.REVERSE_MODULE, *S["reverse teeth"], phase=phase)
    return body - splined(count, big + .1, small + .1, a - 1, b + 1, .015)


def baulk_ring(name, side, big=BIG, small=SMALL, count=33):
    """A bronze ring; side: which way its cone opens towards the gear."""
    a, b = S["ring " + name]
    wide, narrow = big - 2.2, big - 3.9
    inner = [(narrow, a), (wide, b)] if side > 0 else [(wide, a), (narrow, b)]
    body = turned([inner[0], (small - .6, a), (small - .6, b), inner[1]], 48)
    edge = (b - 2.4, b) if side > 0 else (a, a + 2.4)
    body += dogs(count, big, small, *edge, -side) - cylinder(small - .2, a - 1, b + 1, 40)
    return body - union(around(box(small - 5, big + 1, -4.4, 4.4, (a - 1) if side > 0 else (a + 3), (b - 3) if side > 0 else (b + 1)), 3, 90))


def layshaft():
    z0, z1 = S["layshaft"]
    core = turned([(0, z0), (21, z0), (21, 252), (19.5, 254), (19.5, 292), (17.6, 294), (17.6, z1 - 1), (M.BEARINGS["layshaft"][0] / 2, z1), (M.BEARINGS["layshaft"][0] / 2, 390), (12, 390), (12, 424), (0, 424)], 40)
    way = np.degrees(np.arctan2(M.idler_centre()[1] + C, M.idler_centre()[0]))
    a, b = S["reverse teeth"]
    body = union([core, _teeth("input", False, *S["input gear"]), _teeth("3", False, *S["gear 3"]), _teeth("2", False, *S["gear 2"]),
                  _teeth("1", False, *S["gear 1"]), gear(M.TEETH["R"][1], M.REVERSE_MODULE, a, b, phase=way)])
    r = M.LAY_PIN_D / 2
    body = body - cylinder(r + .5, z0 - 5, 430, 28) - cylinder(r + 3.2, z0 - 1, z0 + 32, 28)
    needles = [*around(rod(1.45, (r + 1.6, 0, z0 + 3), (r + 1.6, 0, z0 + 29), 6), 19), tube(r + 3.3, r + .3, z0, z0 + 2.4, 28), tube(r + 3.3, r + .3, z0 + 29.6, z0 + 32, 28)]
    return union([body, *needles]).translate(LAY)


def layshaft_fifth():
    a, b = S["gear 5"]
    n0, n1 = S["nut 5"]
    wheel = _teeth("5", False, a, b)
    wheel = wheel - tube(39, 24, a - 1, a + 4) - tube(39, 24, b - 4, b + 1)
    nut = union([cylinder(20, n0, n0 + 3.5, 40), splined(12, 19, 16.8, n0 + 3, n1)])
    return union([wheel, nut]).translate(LAY) - cylinder(12.05, a - 5, n1 + 5, 32).translate(LAY)


def idler():
    a = M.IDLER_REST
    lay_way = np.degrees(np.arctan2(M.idler_centre()[1] + C, M.idler_centre()[0]))
    body = gear(M.IDLER, M.REVERSE_MODULE, a, a + M.IDLER_WIDTH, phase=lay_way + 180 + 180 / M.IDLER)
    collar = turned([(0, a - 7.8), (19, a - 7.8), (19, a - 5.2), (15.5, a - 5.2), (15.5, a + 1), (0, a + 1)], 36)
    return (union([body, collar]) - cylinder(8.1, a - 20, a + 30, 28)).translate((*M.idler_centre(), 0))


# --- Casings ---------------------------------------------------------------------------------------------------------
CASE_BOLTS = [(58, 68), (56, -92)]            # bell housing to case, either side
EXT_BOLTS = [(33, 74), (60, -12), (52, -114)]     # extension to case, either side: six in all, c326
CASE_FRONT = both([(0, 93), (58, 93), (73, 82), (76, 60), (66, 36), (66, -58), (74, -84), (66, -106), (40, -130), (0, -137)])


BELL_FLANGE = both([(0, 199), (60, 201), (86, 196), (104, 172), (146, 128), (170, 62), (177, 28), (174, -12), (160, -62), (122, -112), (70, -152), (0, -166)])


def starter():
    """Where the starter's nose begins and ends, and its three bolts on the flange."""
    a = M.STARTER
    return *(M.engine_to_gearbox((*a["at"], z)) for z in a["z"]), [M.engine_to_gearbox((*b, a["z"][0]))[:2] for b in a["bolts"]]


def starter_lobe():
    """The flange runs out round the starter's hole and its bolts, on the passenger's side."""
    (x, y, _), _, bolts = starter()
    return CrossSection.batch_hull([disc(12.5, b) for b in bolts] + [disc(M.STARTER["nose"] + 11, (x, y)), disc(20, (90, 10)), disc(20, (80, -90))])


def bell_housing():
    skirt = both([(0, 180), (46, 180), (64, 168), (88, 140), (112, 110), (134, 76), (150, 34), (153, 6), (151, -22), (140, -68), (112, -109), (62, -143), (0, -156)])
    drum = both([(0, 164), (44, 162), (72, 146), (100, 116), (126, 82), (142, 44), (146, 6), (143, -34), (128, -74), (98, -112), (56, -137), (0, -149)])
    neck = both([(0, 97), (40, 96), (62, 88), (76, 66), (82, 30), (82, -30), (78, -72), (62, -106), (34, -130), (0, -138)])
    back = both([(0, 93), (40, 93), (60, 86), (72, 64), (74, 24), (74, -40), (72, -78), (58, -108), (34, -131), (0, -137)])
    lip, skirt, drum, neck, back = (eased(o, by, 96) for o, by in ((BELL_FLANGE, 10), (skirt, 30), (drum, 30), (neck, 24), (back, 20)))
    blend = lambda p, q, t: p + (q - p) * t
    shapes = [(M.REAR_PLATE, lip), (13, lip), (13.4, skirt), (40, skirt), (104, drum), (118, blend(drum, neck, .22)), (134, blend(drum, neck, .60)), (148, blend(drum, neck, .92)), (M.BELL - 14, neck), (M.BELL, back)]
    outer = loft(shapes)
    inner = loft([(-1, inset(skirt, W)), (40, inset(skirt, W)), (102, inset(drum, W)), (116, inset(shapes[5][1], W + 1)), (132, inset(shapes[6][1], W + 2)), (145, inset(shapes[7][1], W + 3)), (M.BELL - 14, inset(neck, 11))])
    ears = [disc(17, (sx * x, y)).extrude(13 - M.REAR_PLATE).translate((0, 0, M.REAR_PLATE)) for x, y in M.BELL_BOLTS for sx in (-1, 1)]
    ears += [disc(14, (sx * x, y)).extrude(20).translate((0, 0, M.BELL - 20)) for x, y in CASE_BOLTS for sx in (-1, 1)]
    ribs = [loft([(13, [(-3, y0), (3, y0), (3, y1), (-3, y1)]), (M.BELL - 2, [(-3, y2), (3, y2), (3, y3), (-3, y3)])])
            for y0, y1, y2, y3 in ((150, 193, 60, 97), (-162, -130, -142, -100))]
    window = box(-200, -90, -52, 6, 92, 142)                           # the fork comes out here, on the driver's side
    frame = box(-154, -100, -60, 14, 84, 150) - inner
    lx, ly, ls = M.CLUTCH_LUG                                           # holds the sheath of the clutch cable
    lug = union([box(lx - 9, -140, ly - 11, ly + 11, ls - 4, ls + 4) - box(lx - 12, lx + 4.5, ly - 5, ly + 5, 50, 80), box(lx + 18, -140, ly - 7, ly + 5, 30, ls + 2)]) - inner
    px, py = M.FORK_PIVOT
    post = cylinder(10, 132, 158, 24).translate((px, py, 0)) ^ outer
    nose, end, bolts = starter()                                        # a pocket round the starter's nose, open towards the flywheel
    way, long, wide = (end - nose) / np.linalg.norm(end - nose), np.linalg.norm(end - nose), M.STARTER["nose"] + 3.5
    pocket = put(turned([(0, 4), (wide + W, 4), (wide + W, long - 12), (wide - 6, long + 11), (0, long + 11)], 56), nose, way)
    room = put(turned([(0, -5), (wide, -5), (wide, long - 15), (wide - 12, long + 5), (0, long + 5)], 56), nose, way)
    bosses = [prism(starter_lobe(), M.REAR_PLATE, 13), *[cylinder(12.5, M.REAR_PLATE, 26, 24).translate((*b, 0)) for b in bolts]]
    webs = [put(prism([(0, 0), (52, 0), (0, 19)], -2.5, 2.5), (54 * np.cos(a), 54 * np.sin(a), M.BELL - 14.5), (-np.sin(a), np.cos(a), 0), (np.cos(a), np.sin(a), 0)) ^ outer
            for a in np.radians((20, 65, 115, 160, 235, 270, 305))]
    holes = [cylinder(6.2, -1, 14, 16).translate((sx * x, y, 0)) for x, y in M.BELL_BOLTS for sx in (-1, 1)]
    holes += [cylinder(6.2, M.BELL - 40, M.BELL + 1, 16).translate((sx * x, y, 0)) for x, y in CASE_BOLTS for sx in (-1, 1)]
    holes += [cylinder(49, M.BELL - 20, M.BELL + 1, 56), cylinder(9.5, M.BELL - 20, M.BELL + 1, 24).translate(RAIL), window]
    holes += [room, *[cylinder(5.1, -1, 27, 14).translate((*b, 0)) for b in bolts]]
    screws = [put(bolt(12, 32, washer=22), (sx * x, y, M.BELL - 20), (0, 0, 1)) for x, y in CASE_BOLTS for sx in (-1, 1)]
    return union([cut(union([cut(union([outer, *ears, *ribs, *bosses, pocket]), inner), frame, lug, post, *webs]), holes), *screws])


def case():
    z0, z1, half = M.BELL, END, M.CASE_HALF
    points = both([(0, M.CASE_TOP - 4), (half - 6, M.CASE_TOP - 4), (half, 82), (half, -66), (half - 14, -106), (34, M.CASE_BOTTOM[0]), (0, M.CASE_BOTTOM[0])])
    outer = solid(cq.Workplane("XY", origin=(0, 0, z0)).polyline(points).close().extrude(z1 - z0).edges("|Z").fillet(9), .2, .35)
    along = np.array([[0, 0, 1.0, 0], [0, 1, 0, 0], [1, 0, 0, 0]])     # drawn in (z, y), given depth across
    slope = prism([(z0 + 96, -200), (z1 + 10, -200), (z1 + 10, M.CASE_BOTTOM[1] + 4), (z1, M.CASE_BOTTOM[1]), (z0 + 96, M.CASE_BOTTOM[0])], -120, 120).transform(along)
    room = np.array(points) * [(half - W) / half, 1]
    room[:, 1] = np.where(room[:, 1] < -100, room[:, 1] + W, room[:, 1])
    inner = solid(cq.Workplane("XY", origin=(0, 0, z0 + 15)).polyline([tuple(p) for p in room]).close().extrude(M.CASE - 31).edges("|Z").fillet(6), .2, .35)
    x, y = M.idler_centre()
    bulge = prism(outline([(z0 + 112, y - 36), (z1, y - 36), (z1, y + 38), (z0 + 122, y + 38)], 10), 0, 24, .93).transform(np.array([[0, 0, -1.0, 24 - 82], [0, 1, 0, 0], [1, 0, 0, 0]]))
    hollow = cylinder(30.5, z0 + 118, z1 - 15, 40).translate((x, y, 0))
    top = box(-72, 72, 84, M.CASE_TOP, z0, z1)
    front = prism(eased(CASE_FRONT, 9, 96), z0, z0 + 12)
    ears = [cylinder(14, z0, z0 + 14, 24).translate((sx * px, py, 0)) for px, py in CASE_BOLTS for sx in (-1, 1)]
    ears += [cylinder(12.5, z1 - 16, z1, 24).translate((sx * px, py, 0)) for px, py in EXT_BOLTS for sx in (-1, 1)]
    ribs = [box(sx * half - 5, sx * half + 5, -104, 86, z - 3, z + 3) for sx in (-1, 1) for z in (z0 + 60, z0 + 104)]
    ribs += [box(half - 4, half + 5, h - 3, h + 3, z0 + 5, z1 - 5) for h in (38, -36)] + [box(-half - 5, -half + 4, h - 3, h + 3, z0 + 5, z1 - 5) for h in (38,)]
    ribs += [box(-3, 3, M.CASE_BOTTOM[0] - 5, -100, z0, z0 + 90)]
    bosses = [rod(16, (half - 4, -62, z0 + 82), (half + 9, -62, z0 + 82), 28), put(hexagon(22, 0, 6), (half + 8, -62, z0 + 82), (1, 0, 0)),       # filler and level plug
              rod(14, (-half + 4, M.LEVER_PIVOT, z0 + 142), (-half - 11, M.LEVER_PIVOT, z0 + 142), 24)]                                                            # pivot of the reverse lever
    shell = union([outer - slope, top, front, *ears, *ribs, bulge, *bosses])
    shell = cut(shell, inner - slope.translate((0, W, 0)), hollow, box(-58, 58, 60, 120, z0 + 16, z1 - 17))
    p0, p1 = S["input bearing"]
    holes = [cylinder(M.BEARINGS["input"][1] / 2 + .1, z0 - 1, p1 + .1, 56), cylinder(38, p1 - 3, p1 + 1, 48),
             cylinder(M.BEARINGS["main"][1] / 2 + .1, z1 - 17.2, z1 + 1, 56), cylinder(M.BEARINGS["layshaft"][1] / 2 + .1, z1 - 17.2, z1 + 1, 48).translate(LAY),
             cylinder(M.LAY_PIN_D / 2, z0 - 1, z0 + 20, 28).translate(LAY), cylinder(M.RAIL_D / 2 + .2, z0 + 2, z1 + 1, 24).translate(RAIL),
             cylinder(8, z1 - 40, z1 + 1, 24).translate((x, y, 0))]
    holes += [cylinder(6.1, z0 - 1, z0 + 15, 14).translate((sx * px, py, 0)) for px, py in CASE_BOLTS for sx in (-1, 1)]
    holes += [cylinder(3.1, z0 - 1, z0 + 12, 10).translate((39.5 * np.cos(a), 39.5 * np.sin(a), 0)) for a in np.radians((45, 135, 225, 315))]
    holes += [rod(3.1, (a, 70, c), (a, M.CASE_TOP + 1, c), 10) for a, c in _cover_bolts()]
    holes += [rod(9.1, (-half - 20, M.LEVER_PIVOT, z0 + 142), (-half + 12, M.LEVER_PIVOT, z0 + 142), 24)]
    holes += [cylinder(4.2, z1 - 17, z1 + 1, 14).translate((sx * px, py, 0)) for px, py in EXT_BOLTS for sx in (-1, 1)]
    pin = cylinder(7.95, S["reverse teeth"][0] - 6, z1 - 1, 24).translate((x, y, 0))                 # fixed axle of the reverse idler
    return union([cut(shell, holes), pin])


def _cover_bolts():
    return [(sx * 64.5, z) for sx in (-1, 1) for z in (M.BELL + 12, M.BELL + 74, M.BELL + 140, END - 12)] + [(0, M.BELL + 9), (0, END - 9)]


def rear_plate():
    """The sheet between engine and bell housing; it closes the housing round the flywheel and carries the starter."""
    plate = eased(BELL_FLANGE, 10, 96)
    sheet = prism(plate, 0, M.REAR_PLATE) + prism(starter_lobe(), 0, M.REAR_PLATE) + union([disc(17, (sx * x, y)).extrude(M.REAR_PLATE) for x, y in M.BELL_BOLTS for sx in (-1, 1)])
    opening = prism(outline([(-66, 150), (66, 150), (92, 96), (96, 20), (84, -40), (52, -78), (0, -90), (-52, -78), (-84, -40), (-96, 20), (-92, 96)], 14), -1, 5)
    nose, _, bolts = starter()
    holes = [cylinder(M.STARTER["nose"] + .4, -1, 5, 40).translate((*nose[:2], 0)), *[cylinder(5.4, -1, 5, 14).translate((*b, 0)) for b in bolts]]
    return cut(sheet, opening, holes, [cylinder(6.2, -1, 5, 16).translate((sx * x, y, 0)) for x, y in M.BELL_BOLTS for sx in (-1, 1)])


def cover():
    z0, z1 = M.BELL, END
    y = M.CASE_TOP
    flat = lambda b: b.transform(np.array([[1.0, 0, 0, 0], [0, 0, 1, y], [0, -1, 0, 0]]))          # drawn in x and -z, standing up in y
    plate = flat(prism(outline([(-71, -z0 - 2), (71, -z0 - 2), (71, -z1 + 2), (-71, -z1 + 2)], 7), 0, 3))
    raised = [solid(cq.Workplane("XY").box(92, 7, b - a).edges("|Y").fillet(8).faces(">Y").edges().chamfer(3).translate((0, y + 5.5, (a + b) / 2)), .2, .4) for a, b in ((z0 + 26, z0 + 96), (z0 + 122, z1 - 26))]
    band = box(-46, 46, y + 2, y + 5, z0 + 100, z0 + 118)
    bolts = [put(bolt(6, 16, washer=13), (x, y + 3, z), (0, -1, 0)) for x, z in _cover_bolts()]
    return union([plate, *raised, band, *bolts])


def extension():
    z0 = END
    e0 = both([(0, 92), (22, 91), (36, 80), (46, 52), (60, 16), (66, -30), (66, -92), (52, -124), (26, -135), (0, -136)])
    e1 = both([(0, 87), (18, 85), (26, 70), (36, 46), (46, 16), (48, -8), (46, -40), (38, -62), (20, -74), (0, -76)])
    e2 = both([(0, 84), (13, 82), (17, 70), (20, 48), (30, 26), (35, 0), (32, -16), (24, -26), (12, -33.5), (0, -35)])
    e0, e1, e2 = eased(e0, 18, 96), eased(e1, 16, 96), eased(e2, 9, 96)
    shapes = [(z0, e0), (z0 + 36, e0), (z0 + 56, e0 + (e1 - e0) * .42), (z0 + 78, e1), (z0 + 100, e1 + (e2 - e1) * .55), (z0 + 122, e2)]
    outer = loft(shapes)
    inner = loft([(z0 - 1, inset(e0, W)), (z0 + 34, inset(e0, W)), (z0 + 54, inset(shapes[2][1], W)), (z0 + 76, inset(e1, W)), (z0 + 116, inset(e2, 7.5))])
    flange = union([prism(e0, z0, z0 + 11), *[cylinder(12.5, z0, z0 + 14, 24).translate((sx * x, y, 0)) for x, y in EXT_BOLTS for sx in (-1, 1)]])
    r = M.EXT_TUBE_D / 2
    end, lever = M.OVERALL, M.LEVER_S
    long = [turned([(0, z0 + 90), (r + 1, z0 + 90), (r, z0 + 140), (r - 2, end - 60), (r - 2, end - 30), (r + 3, end - 24), (r + 3, end), (0, end)], 48),
            cylinder(14.5, z0 + 90, lever, 32).translate(RAIL), box(-3.5, 3.5, 20, 56, z0 + 100, lever - 20),
            box(-r - 1, r + 1, -3, 3, z0 + 100, end - 40), box(-3, 3, -r - 6, 0, z0 + 96, M.MOUNT_S)]
    socket = put(turned([(0, 34), (27, 34), (32, 44), (32, M.RAIL_UP + 23), (34, M.RAIL_UP + 24), (34, M.RAIL_UP + 29), (0, M.RAIL_UP + 29)], 44), (0, 0, lever), (0, 1, 0), (1, 0, 0))
    pad_y = M.MOUNT_PAD_Y
    pad = union([box(-27, 27, pad_y, pad_y + 9, M.MOUNT_S - 27, M.MOUNT_S + 27), box(-14, 14, pad_y, -20, M.MOUNT_S - 14, M.MOUNT_S + 14)])
    pad += union([box(sx * 22 - 2.5, sx * 22 + 2.5, pad_y, -14, M.MOUNT_S - 26, M.MOUNT_S + 26) for sx in (-1, 1)])
    boss = rod(18, (-66, -31, M.SPEEDO_S), (0, -31, M.SPEEDO_S), 32)
    switch = rod(12, (-46, M.RAIL_UP, lever - 52), (0, M.RAIL_UP, lever - 52), 24)
    solid_part = union([outer, flange, *long, socket, pad, boss, switch])
    rail_hole = cylinder(M.RAIL_D / 2 + .3, z0 - 1, lever, 24).translate(RAIL)
    bore = turned([(0, z0 + 100), (24, z0 + 100), (26, z0 + 120), (26, end - 120), (18.0, end - 116), (18.0, end - 14), (M.OUTPUT_SEAL[1] / 2 + .05, end - 13), (M.OUTPUT_SEAL[1] / 2 + .05, end + 1), (0, end + 1)], 48)
    well = put(cylinder(25.5, 36, M.RAIL_UP + 40, 40), (0, 0, lever), (0, 1, 0), (1, 0, 0))
    holes = [cylinder(4.4, z0 - 1, z0 + 20, 14).translate((sx * x, y, 0)) for x, y in EXT_BOLTS for sx in (-1, 1)]
    holes += [rod(6.6, (0, pad_y - 1, M.MOUNT_S), (0, -26, M.MOUNT_S), 16), rod(13.6, (-70, -31, M.SPEEDO_S), (14, -31, M.SPEEDO_S), 28),
              rod(7, (-50, M.RAIL_UP, lever - 52), (0, M.RAIL_UP, lever - 52), 18)]
    bolts = [put(bolt(8, 26, washer=17), (sx * x, y, z0 + 14), (0, 0, -1)) for x, y in EXT_BOLTS for sx in (-1, 1)]
    return union([cut(solid_part, inner, bore, rail_hole, well, holes), *bolts])


def retainer():
    z = M.BELL
    r = M.RETAINER_D / 2
    d, e, w = (v / 2 for v in M.INPUT_SEAL)
    body = turned([(13.2, z - 84), (r - .8, z - 84), (r, z - 83), (r, z - 20), (e + 5, z - 12), (e + 5, z - 8), (46.5, z - 8), (46.5, z), (35.5, z), (35.5, z - 2), (e, z - 2), (e, z - 3 - 2 * w), (15, z - 4 - 2 * w), (13.2, z - 15)], 48)
    body += turned([(d + .1, z - 6), (d + 1.2, z - 2.2 - 2 * w), (e, z - 2.2 - 2 * w), (e, z - 2.2), (e - 2, z - 2.2), (e - 2, z - 1 - 2 * w), (d + 1.8, z - 1 - 2 * w)], 40)      # oil seal
    return union([body, *[put(bolt(6, 14, washer=12), (39.5 * np.cos(a), 39.5 * np.sin(a), z - 8), (0, 0, 1)) for a in np.radians((45, 135, 225, 315))]])


def extension_seal():
    end = M.OVERALL
    bore, outside = M.OUTPUT_SEAL[0] / 2, M.OUTPUT_SEAL[1] / 2
    return turned([(bore + 1, end - 12), (outside, end - 12), (outside, end), (33, end), (33, end + 1), (bore + 3, end + 1), (bore + .1, end - 5)], 48)


def speedo_gear():
    y, s = -31, M.SPEEDO_S
    toothed = put(gear(14, 1.7, -14, 14, helix=-35, bevel=0, points=2, layers=5), (0, y, s), (-1, 0, 0))
    return union([toothed, rod(6, (-14, y, s), (-60, y, s), 20), rod(13.4, (-44, y, s), (-68, y, s), 28), rod(19, (-66.5, y, s), (-71, y, s), 28), rod(10, (-71, y, s), (-86, y, s), 20)])


def reverse_switch():
    s, y = M.LEVER_S - 52, M.RAIL_UP
    return union([rod(6.9, (-14, y, s), (-47, y, s), 18), put(hexagon(22, 0, 9), (-46, y, s), (-1, 0, 0)), rod(8, (-55, y, s), (-70, y, s), 18),
                  *[box(-80, -69, y + d - 1, y + d + 1, s - 3, s + 3) for d in (-4, 4)]])


# --- Shift mechanism -------------------------------------------------------------------------------------------------
def selector_rail():
    z0, z1 = M.BELL + 4, M.LEVER_S - 9
    body = cylinder(M.RAIL_D / 2, z0, z1, 28).translate(RAIL)
    notches = [ball(3.4, (0, M.RAIL_UP + M.RAIL_D / 2 + .6, z0 + 8 + k * M.SLIDE), 12) for k in range(3)]
    finger = union([cylinder(12, z1 - 14, z1, 28).translate(RAIL), box(-7, 7, M.RAIL_UP - 25, M.RAIL_UP, z1 - 13, z1 - 1), rod(4, (0, M.RAIL_UP - 18, z1 - 4), (0, M.RAIL_UP - 18, z1 + 8), 16), ball(6, (0, M.RAIL_UP - 18, z1 + 10), 14)])
    return cut(union([body, finger]), notches)


def fork(name, outer=36.0, hub=30.0, lean=0.0):
    """A shift fork: a hub on the rail and two arms in the sleeve's groove."""
    z = M.FORK_AT[name]
    inner = outer - 4.2 + .6
    arms = tube(outer + 8, inner, z - 3.4, z + 3.4, 56) - box(-80, 80, -80, -inner * .30, z - 10, z + 10)
    tips = [cylinder(6.4, z - 3.4, z + 3.4, 20).translate((sx * (inner + 5.4), -inner * .30, 0)) - cylinder(inner, z - 5, z + 5, 48) for sx in (-1, 1)]
    neck = union([box(-13, 13, inner + 3, M.RAIL_UP, z - 3.4, z + 3.4), box(-3, 3, inner + 6, M.RAIL_UP, z - 8, z + 8)])
    boss = cylinder(13.5, z - hub / 2 + lean, z + hub / 2 + lean, 32).translate(RAIL)
    lug = box(-19, -8, M.RAIL_UP - 6, M.RAIL_UP + 5, z - hub / 2 + lean, z + hub / 2 + lean)
    return union([arms - cylinder(inner, z - 10, z + 10, 48), *tips, neck - cylinder(outer + 1, z - 12, z - 3.4, 48) - cylinder(outer + 1, z + 3.4, z + 12, 48), boss, lug]) - cylinder(M.RAIL_D / 2 + .15, z - 80, z + 80, 24).translate(RAIL)


def reverse_lever():
    """The relay lever, on a pivot in the case's side: the rail pushes its top back and its foot draws the idler forward."""
    pz, py, x0 = M.BELL + 142, M.LEVER_PIVOT, -58.8
    a = M.IDLER_REST - 2.6                                                  # middle of the groove in the idler's collar
    across = np.array([[0, 0, 1.0, x0], [0, 1, 0, 0], [1, 0, 0, 0]])
    arm = prism(outline([(pz - 9, py), (pz - 5, 58), (pz + 5, 58), (pz + 10, py), (a + 4, -22), (a + 2, -35), (a - 2, -35), (a - 5, -20)], 2), 0, 4).transform(across)
    ix, iy = M.idler_centre()
    shoe = box(x0, ix + 12, -39, -33.5, a - 1.5, a + 1.5) - cylinder(15.9, a - 5, a + 5, 32).translate((ix, iy, 0))
    pivot = rod(9, (x0 - 17, py, pz), (x0 + 6, py, pz), 24)
    top = box(x0, x0 + 40, 53, 59, pz - 3, pz + 4) - cylinder(18.5, pz - 60, pz + 60, 32).translate(RAIL)
    return union([arm, shoe, pivot, top])


def reverse_selector():
    """The block pinned to the rail that carries the finger, with the C-shaped plate that locks the other forks."""
    z = M.BELL + 116.0
    block = cylinder(14, z - 14, z + 14, 32).translate(RAIL) + box(-20, 0, M.RAIL_UP - 10, M.RAIL_UP + 2, z - 8, z + 8)
    plate = tube(22.5, 14.6, z - 2.5, z + 2.5, 48) - box(-8, 8, -40, 0, z - 5, z + 5)
    return cut(union([block, plate.translate(RAIL)]), cylinder(M.RAIL_D / 2 + .1, z - 40, z + 40, 24).translate(RAIL)) + rod(2.4, (0, M.RAIL_UP + 6, z + 8), (0, M.RAIL_UP + 16, z + 8), 12)


# --- Mount -----------------------------------------------------------------------------------------------------------
def mount():
    s, y = M.MOUNT_S, M.MOUNT_PAD_Y
    y -= .9                                                               # stands level, while the gearbox leans with the engine
    rubber = solid(cq.Workplane("XY").box(62, M.MOUNT_RUBBER, 48).edges("|Y").fillet(8).translate((0, y - 1 - M.MOUNT_RUBBER / 2, s)), .2, .4)
    core = [box(-20, 20, y - 6, y, s - 18, s + 18)]
    plate = prism(outline([(-54, -9), (-30, -27), (30, -27), (54, -9), (54, 9), (30, 27), (-30, 27), (-54, 9)], 4), 0, 3).transform(np.array([[1.0, 0, 0, 0], [0, 0, 1, y - 2 - M.MOUNT_RUBBER], [0, 1, 0, s]]))
    stem = put(bolt(10, 60, washer=30), (0, y - 10 - M.MOUNT_RUBBER, s), (0, 1, 0))
    return union([rubber - rod(5.3, (0, y - 16 - M.MOUNT_RUBBER, s), (0, y + 2, s), 16), *core, plate, stem])


def crossmember():
    s, top, half, up = M.MOUNT_S, M.MOUNT_PAD_Y - 2.9 - M.MOUNT_RUBBER, M.CROSSMEMBER_HALF, M.CROSSMEMBER_UP
    way = smooth_path([(-half, top + up), (-half + 34, top + up - 1), (-92, top + 10), (-50, top), (0, top), (50, top), (92, top + 10), (half - 34, top + up - 1), (half, top + up)], 9)
    sweep = lambda w, h, drop: swept(np.c_[way, np.full(len(way), s)], [(-w / 2, drop), (w / 2, drop), (w / 2, drop + h), (-w / 2, drop + h)])     # z, then downwards
    body = sweep(70, M.CROSSMEMBER_DEEP, 0) - sweep(63, M.CROSSMEMBER_DEEP + 6, 3.2)
    ends = [cylinder(6, 0, 60, 16).transform(np.array([[1.0, 0, 0, sx * (half - 15)], [0, 0, 1, top + up - 40], [0, 1, 0, s + dz]])) for sx in (-1, 1) for dz in (-20, 20)]
    window = box(-22, 22, top - 40, top + 5, s - 17, s + 17)
    bolts = [put(bolt(10, 26, washer=22), (sx * (half - 15), top + up - 4 - 3.4, s + dz), (0, 1, 0)) for sx in (-1, 1) for dz in (-20, 20)]
    return union([cut(body, ends, window), *bolts])
