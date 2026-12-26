"""What carries the car under its floor: front, centre and rear rails with their mounts, sills and jacking points."""
import numpy as np

import floor as F
import measurements as M
from part import pair
from sheet import UPRIGHT, box, cut, field, join, lighter, line, loft, mirrored, placed, rect, rod, rounded, skin, slab, slot, spread, turned, unit

STEEL = "painted steel"
UP = (0, 1, 0)
ALONG = np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)             # outline in z and y, thick towards the passenger's side
T = M.THICK


def table(rows):
    """Smooth curves through the columns of a table whose first column is z."""
    return [line([(r[0], r[k]) for r in rows]) for k in range(1, len(rows[0]))]


def channel(z, inner, outer, low, top=F.roof, flange=M.RAIL_FLANGE, thick=T, r=7.0):
    """An open channel under the floor: flange, wall, bottom, wall, flange."""
    rows = []
    for at in z:
        a, b, y = float(inner(at)), float(outer(at)), float(low(at))
        level = lambda v, w: float(top(np.array(v), np.array(w)))
        ya, yb = (level(v, at) - thick * np.hypot(1, (level(v, at + 3) - level(v, at - 3)) / 6) for v in (a - flange * .5, b + flange * .5))      # more where the floor climbs
        flat = [(a - flange, ya), (a, ya), (a + 1.5, y), (b - 1.5, y), (b, yb), (b + flange, yb)]
        assert min(ya, yb) > y + 8, f"the floor cuts into the rail at z {at}: {ya:.0f}, {yb:.0f} over {y:.0f}"
        size = min(r, (min(ya, yb) - y) * .45)
        q = rounded(flat, [0, 3, size, size, 3, 0], 3)
        rows.append(np.column_stack([q, np.full(len(q), at)]))
    return lighter(skin(np.array(rows), thick))


def oval(at, long, r, way="z"):
    """Outline of an oval hole."""
    d = np.array([0, 1.0]) if way == "z" else np.array([1.0, 0])
    return slot(np.array(at) - d * long / 2, np.array(at) + d * long / 2, r)


# --- front rail ------------------------------------------------------------------------------------------------------------
top_y, low_y, front_in, front_out = table(M.FRONT_RAIL)


def tube(z, inner, outer, low, top, thick=T, r=6.0):
    """A closed box of sheet metal along z."""
    def ring(at, grow):
        q = rounded([(float(inner(at)) + grow, float(low(at)) + grow), (float(outer(at)) - grow, float(low(at)) + grow), (float(outer(at)) - grow, float(top(at)) - grow), (float(inner(at)) + grow, float(top(at)) - grow)], r - grow, 3, True)
        return np.column_stack([q, np.full(len(q), at)])
    z = np.asarray(z, float)
    return loft([ring(at, 0) for at in z]) - loft([ring(min(max(at, z[0] - 1), z[-1] + 1) if 0 < k < len(z) - 1 else at + (-1 if k == 0 else 1), thick) for k, at in enumerate(z)])


def front_rail():
    z = np.unique(np.concatenate([[r[0] for r in M.FRONT_RAIL], np.linspace(1420, 1620, 9)]))
    rail = tube(z, front_in, front_out, low_y, top_y)
    # its leg down the bulkhead
    y, zf, a, b = (line([(k, r[c]) for k, r in enumerate(M.RAIL_LEG)]) for c in range(4))
    rows = []
    for s in np.linspace(0, len(M.RAIL_LEG) - 1, 15):
        h, front, x0, x1 = float(y(s)), float(zf(s)), float(a(s)), float(b(s))
        slope = np.array([float(y(min(s + .1, 4)) - y(max(s - .1, 0))), float(zf(min(s + .1, 4)) - zf(max(s - .1, 0)))])
        n = np.array([-slope[1], slope[0]]) / np.hypot(*slope)                       # to the bulkhead, in (y, z)
        n = -n if n[1] > 0 else n
        deep = M.LEG_DEPTH * (1 - .45 * s / 4)
        back = np.array([h, front]) + n * deep
        flat = [(x0 - 13, *back), (x0, *back), (x0, h, front), (x1, h, front), (x1, *back), (x1 + 13, *back)]
        rows.append(rounded(np.array(flat), [0, 3, 7, 7, 3, 0], 3))
    leg = lighter(skin(np.array(rows), T))
    top = slab(rect(float(front_in(1040)) + .5, float(front_out(1040)) - .5, 474, 557.5, 4), T, (0, 0, 1040), np.eye(3))
    # bracket under it that takes the crossmember's front leg
    z0, z1 = M.LEG_HANGER["z"]
    foot = M.LEG_HANGER["y"]
    x0, x1 = 349.0, 404.0
    side = [(z0 - 8, 412), (z1 + 6, 412), (z1 - 6, foot + 40), (z1 - 14, foot), (z0 + 14, foot), (z0 + 2, foot + 40)]
    plates = [slab(side, T, (x, 0, 0), ALONG) for x in (x0 + T, x1)]
    pad = box((x0, x1), (foot, foot + 3), (z0 + 14, z1 - 14), 3)
    front = box((x0, x1), (foot, foot + 96), (z1 - 16, z1 - 14.2))
    hx, hz = M.LEG_BOLT
    hanger = cut(join(*plates, pad, front), rod((hx, foot - 5, hz), (hx, foot + 9, hz), 8.5, 20), rod((x0 - 5, foot + 58, (z0 + z1) / 2), (x1 + 5, foot + 58, (z0 + z1) / 2), 13, 24))
    tx, tz = M.TOWER_BOLT
    ring = turned([(9, .3), (31, .3), (31, -.6), (27, -1.4), (9, -1.4)], (tx + 2, float(low_y(tz)), tz), UP, 32)       # the reinforced seat of the tower's bolt
    holes = [rod((tx, 480, tz), (tx, 502, tz), 8, 20), rod((tx, 540, tz), (tx, 570, tz), 14, 24)]
    holes += [rod((330, 470, a), (356, 470, a), 11, 20) for a in (1640, 1700)] + [rod((330, 520, 1130), (360, 520, 1130), 10, 20)]
    holes += [slab(oval((a, 465), 22, 7, "x"), 30, (360, 0, 0), ALONG) for a in M.FRONT_ARM_BOLTS]                       # for the bumper's arm
    return cut(join(rail, leg, top, hanger, ring), *holes)


# --- under the floor -----------------------------------------------------------------------------------------------------------
def centre_rail(sizes, notches=()):
    inner, outer, low = table(sizes)
    z0, z1 = sizes[0][0], sizes[-1][0]
    shape = channel(np.unique(np.concatenate([[r[0] for r in sizes], spread((z0, z1, 34))])), inner, outer, low, F.under)
    holes = [slab(oval((float(inner(a) + outer(a)) / 2, -a), 26, 8), 30, (0, float(low(a)) - 8, 0), UPRIGHT) for a in (-560, -330, -60, 210, 470)]
    holes += [box((float(inner(at)) - 30, float(inner(at)) - 4), (150, 199.5), (at - half, at + half)) for at, half in notches]
    return cut(shape, *holes)


rear_in, rear_out, rear_low, _ = table(M.REAR_RAIL)


def ear_pair(at, way, half, y_top, wide, r, hole=7.2, thick=2.5):
    """Two upright plates with a bolt hole, either side of a rubber eye; they hang from y_top."""
    at, way = np.asarray(at, float), unit(way)
    axes = np.stack([np.cross(UP, way), UP, way], 1)
    a = np.linspace(np.pi, 2 * np.pi, 13)
    outline = np.vstack([np.stack([r * np.cos(a), r * np.sin(a)], 1), [(wide, y_top - at[1]), (-wide, y_top - at[1])]])
    bolt_hole = rod(at - way * 90, at + way * 90, hole, 16)
    return join(*[cut(slab(outline, thick, at + way * s, axes), bolt_hole) for s in (half, -half - thick)])


def rear_rail():
    z = np.unique(np.concatenate([[r[0] for r in M.REAR_RAIL], spread((-1470, -735, 18))]))
    shape = channel(z, rear_in, rear_out, rear_low)
    y, at = M.LOWER_PIVOT
    # it is open below and behind, where the lower arm comes out
    shape = cut(shape, box((409, 491), (120, 238), (-915, at + 34)), rod((370, y, at), (520, y, at), 8, 18))
    x, sz = M.SPRING_SEAT["at"]
    sy, r, dish = M.SPRING_SEAT["y"], M.SPRING_SEAT["r"], M.SPRING_SEAT["dish"]
    seat = turned([(18, 14), (dish - 6, 12), (dish, .4), (r - 3, .4), (r, -5), (r + 1.8, -5), (r + 1.8, 2.4), (dish + 2, 2.4), (dish - 4, 14), (18, 16)], (x, sy, sz), UP, 40)
    shape = cut(shape, rod((x, sy - 6, sz), (x, sy + 6, sz), r - 4, 40))
    p = M.UPPER_PIVOT
    bolt_end = rod(np.array(p["at"]), np.array(p["at"]) + unit(p["way"]) * 120, 15, 24)
    return cut(join(shape, seat, shock_plate()), bolt_end, rod((float(rear_in(-1000)) - 20, 470, -1040), (float(rear_in(-1000)) + 12, 470, -1040), 10, 20))


def upper_arm_mount():
    p = M.UPPER_PIVOT
    roof, half = M.ARM_POCKET[4] - .2, p["half"] + 12
    way = unit(p["way"])
    plate = slab(rect(-36, 36, -half, half, 5), 2.5, (p["at"][0], roof - 2.5, p["at"][2]), np.stack([way, np.cross(UP, way), UP], 1)[:, [1, 0, 2]] * [-1, 1, 1])
    return join(ear_pair(p["at"], p["way"], p["half"], roof, 34, 26, p["hole"]), plate)


def shock_plate():
    """The plate under the floor over the axle, from the rail towards the middle, that carries the shock absorber."""
    p = np.array(M.SHOCK_PLATE, float)
    keep = slab(p * [1, -1], 200, (0, 450, 0), UPRIGHT)

    def under(X, Z):
        """As far below the floor as the plate is thick, measured square to the floor."""
        slope = np.hypot((F.boot(X + 2, Z) - F.boot(X - 2, Z)) / 4, (F.boot(X, Z + 2) - F.boot(X, Z - 2)) / 4)
        return F.boot(X, Z) - (T + .2) * np.hypot(1, slope)
    return field(spread((p[:, 0].min(), p[:, 0].max(), 6)), spread((p[:, 1].min(), p[:, 1].max(), 6)), under, T) ^ keep


def shock_mount():
    s = M.SHOCK_TOP
    x, _, z = s["at"]
    roof = float(F.boot(np.array(x), np.array(z))) - T - .4                                          # under that plate
    ears = ear_pair(s["at"], (0, 0, 1), s["half"], roof, 26, 21)
    return join(ears, box((x - 30, x + 30), (roof - 2.5, roof), (z - s["half"] - 11, z + s["half"] + 11), 5))


end_in, end_out, end_low = table(M.RAIL_END)


def rail_extension():
    z = np.unique(np.concatenate([[r[0] for r in M.RAIL_END], np.linspace(-1740, M.RAIL_END[0][0], 13)]))
    shape = channel(z, end_in, end_out, end_low, F.boot)
    middle = lambda a: float(end_in(a) + end_out(a)) / 2
    holes = [rod((middle(a), float(end_low(a)) - 8, a), (middle(a), float(end_low(a)) + 14, a), 10, 20) for a in (-1800, -1900)]
    return cut(shape, *holes)


def rail_cap(eye=False):
    """The plate that closes the rear end of the rail round the bumper's arm (c19 fig 12); the driver's carries the tow eye."""
    a = M.TAIL + 8
    (x0, x1), (y0, y1) = M.REAR_ARM["x"], M.REAR_ARM["y"]
    low, high = float(end_low(a)) + T + .3, float(F.boot(np.array(620.0), np.array(a + 20))) - .5
    plate = slab(rect(float(end_in(a)) + 3, float(end_out(a)) - 3, low, high, 4), T, (0, 0, a - 1), np.eye(3))
    plate = cut(plate, box((x0 - 1, x1 + 1), (y0 - 1, y1 + 1), (a - 9, a + 9)))
    if not eye:
        return plate
    e = M.TOW_EYE
    (x, y, z), out, bar = e["at"], e["across"] / 2, e["bar"]
    t = np.linspace(0, 2 * np.pi, 41)[:-1]
    ring = lambda r, k: np.stack([x + r * np.cos(t), -z + r * k * np.sin(t)], 1)
    loop = slab(ring(out, .86), bar, (0, y - bar / 2, 0), UPRIGHT, [ring(out - bar, .72)])
    shank = skin(np.array([[(c - w, h, b), (c + w, h, b)] for b, c, w, h in e["neck"]]), 5)
    _, c, w, h = e["neck"][-1]
    return join(plate, loop, shank, box((float(end_out(a)) - 8, c + w), (h - 5, h + 9), (a - 1, a + T - 1)))


# --- sills -----------------------------------------------------------------------------------------------------------------------
def along(section, z, thick):
    q = np.asarray(section, float)
    return skin(np.array([np.column_stack([q, np.full(len(q), at)]) for at in z]), thick)


def notch(z):
    return rod((600, 236, z), (790, 236, z), M.JACK_NOTCH, 32)


def sill_inner():
    q = rounded(M.SILL_INNER, [0, 4, 8, 8, 0, 3, 0], 3)
    shape = along(q[::-1], (M.SILL_FROM, M.SILL_TO), 1.2)
    ribs = []
    for a, b in ((-560, -500), (-430, -330), (-250, -150), (-60, 0), (80, 200), (270, 440)):       # [w] dashes pressed along its top
        ribs.append(slab(oval((a + b) / 2 * np.array([0, 1]) + [0, 0], abs(b - a), 5), 3, (0, 0, 0), np.eye(3)))
    dents = [placed(r, (687.4, 352, 0), np.stack([(0, 1.0, 0), (0, 0, 1.0), (1.0, 0, 0)], 1)) for r in ribs]
    holes = [rod((676, 312, z), (700, 312, z), 13, 28) for z in M.SILL_HOLES]
    return cut(join(shape, *dents), *holes, notch(M.JACK_FRONT), notch(M.JACK_REAR))


def sill_outer():
    q = rounded(M.SILL_OUTER, [0, 4, 4, 4, 0, 1.5, 4, 2, 0], 3)
    shape = along(q[::-1], (M.SILL_FROM, M.SILL_TO), 1.2)
    beads = []
    level = lambda x: np.interp(x, [703, 747], [328.5, 314]) + 1.2
    for z in M.STEP_BEADS:                                                          # ridges across the step, as wide as in the photos
        ring = lambda x, h, half: np.array([(x, level(x) - .8, z - half - 3), (x, level(x) + h, z - half), (x, level(x) + h, z + half), (x, level(x) - .8, z + half + 3)])
        beads.append(loft([ring(711, .1, 11), ring(715, 2.2, 14), ring(738, 2.2, 14), ring(742, .1, 11)]))
    return cut(join(shape, *beads), notch(M.JACK_FRONT), notch(M.JACK_REAR))


def jack_support(z):
    """Plate inside the sill at the notch for the jack: a pressed hexagon stiffens it, its front end curves to the inner wall."""
    p = M.JACK_PLATE
    half, (y0, y1), x, (hy, hr, deep) = p["half"], p["y"], p["x"], p["hexagon"]
    outline = rounded([(z - half, y0), (z + half - 8, y0), (z + half - 8, y1), (z + 6, y1), (z + 6, y1 - 7), (z - half + 14, y1 - 7), (z - half, y1 - 20)], [3, 0, 0, 3, 3, 6, 6], 3, True)
    six = lambda r: [(z + r * np.cos(a), hy + r * np.sin(a)) for a in np.arange(6) * np.pi / 3]
    plate = join(slab(outline, 1.6, (x, 0, 0), ALONG), slab(six(hr + 1.6), deep + 1.6, (x, 0, 0), ALONG))
    plate = cut(plate, slab(six(hr), deep, (x + .01, 0, 0), ALONG))
    inner = lambda y: float(np.interp(y, [251.5, 259, 262], [706, 690, 690])) + 1.5                    # just off the inner wall
    rows = []
    for y in (y0 + 5, y0 + 9, 262.0, 280.0, y1):
        q = rounded([(x - .8, z + half - 9), (x - .8, z + half), (inner(y), z + half + 5), (inner(y), z + half + 17)], [0, 7, 5, 0], 4)
        rows.append(np.column_stack([q[:, 0], np.full(len(q), y), q[:, 1]]))
    return cut(join(plate, lighter(skin(np.array(rows), 1.6, True))), notch(z))


def parts():
    down = (.10, -.70, 0)
    yield from pair("front-rail", "Front rail", "Larguero delantero", front_rail(), STEEL, "scan",
                    "Top and both edges on the scan, 201 mm of its length seen bare on the passenger's side; underside set by the crossmember's rubbers, leg and bracket from the catalogue's drawing", (.16, -.05, .10), 5,
                    ([(19, "4"), (19, "2")], [(19, "3"), (19, "1")]), "body-rails")
    yield from pair("centre-rail", "Centre rail", "Larguero central", centre_rail(M.CENTRE_RAIL, M.RAIL_NOTCHES), STEEL, "scan",
                    "Lower edges traced in four photos, front end in eight; the passenger's lies up to 20 mm further out and was measured on its own. Ford's drawing has the front end turned up along the toe panel; here both end open and straight", down, 4, ([(19, "6")], [(19, "5")]), "body-rails", mirrored(centre_rail(M.CENTRE_RAIL_RIGHT)))
    yield from pair("rear-rail", "Rear rail with spring seat, arm pivots and shock absorber mount", "Larguero trasero con asiento de espiral y soportes de brazos y amortiguador", join(rear_rail(), upper_arm_mount(), shock_mount()), STEEL, "drawing",
                    "Form from the catalogue's drawing, held by the arms, the spring, the bump rubber and the shock absorber of the drivetrain group; the photos show only its front edge. The brackets of upper arm and shock absorber are estimated",
                    (.10, -.62, -.10), 4, ([(19, "8")], [(19, "7")]), "body-rails")
    extension = rail_extension()
    yield from pair("rear-rail-extension", "Rear end of the rear rail", "Extensión larguero trasero", join(extension, rail_cap(True)), STEEL, "drawing",
                    "Hidden by the fuel tank and the silencer. Its end lies where the bumper's arm comes through the skirt in two photos; the tow eye on the driver's side is seen in one", (.10, -.58, -.35), 4,
                    ([(19, "10"), (19, "12")], [(19, "9"), (19, "12")]), "body-rails", mirrored(join(extension, rail_cap())))
    yield from pair("sill-inner", "Inner sill", "Refuerzo lateral de zócalo", sill_inner(), STEEL, "scan", "Inner wall and top edge in three photos, lower edge from the bodywork; holes from the pressing sold for the Cortina", (.30, -.22, 0), 5,
                    ([(21, "12")], [(21, "12")]), "sills")
    yield from pair("sill-step", "Outer sill with the step under the door", "Zócalo con apoyo de puerta", sill_outer(), STEEL, "scan", "Nine ridges across the step placed in four photos; the step itself lies 32 mm lower than measured, under the bodywork's door", (.38, -.20, 0), 6,
                    ([(21, "14")], [(21, "14")]), "sills")
    both = [(21, "27"), (21, "30")]
    yield from pair("jacking-points", "Jacking points, front and rear", "Apoyos de crique, lado", join(jack_support(M.JACK_FRONT), jack_support(M.JACK_REAR)), STEEL, "drawing",
                    "Stand inside the closed sill; form from the catalogue's drawing, place from the notches in the inner sill sold for the Cortina", (.24, -.40, 0), 4, (both, both), "sills")
