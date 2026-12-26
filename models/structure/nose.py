"""The engine bay's sides and front: inner wings, battery tray, hood hinge plates, radiator support and the arms of the front bumper."""
import numpy as np

import measurements as M
import rails as R
from part import Part, pair
from sheet import UPRIGHT, bolt, box, cut, field, join, lighter, line, loft, mirrored, rect, rod, rounded, skin, slab, slot, spread, step, turned

STEEL = "painted steel"
UP = (0, 1, 0)
SIDEWAYS = np.stack([(0, 0, 1.0), (0, 1.0, 0), (-1.0, 0, 0)], 1)          # outline in z and y, thick towards the passenger's side
gutter = line([(z * 1000, y * 1000) for z, y in M.BODY.GUTTER])
flank_z = line([(y, z) for y, z in M.WING_FLANK] + [(700, 1060)])


# --- inner wing -----------------------------------------------------------------------------------------------------------
def cabin_block():
    """The room behind the bulkhead beside the wheel arch, for trimming the wing."""
    line_ = [(600, 200)] + [(z - 20, y) for y, z in M.TOE if y < 560] + [(M.WALL_Z, 600), (M.WALL_Z, float(M.LEDGE[0][1])), (600, float(M.LEDGE[0][1]))]
    return slab(line_, 400, (900, 0, 0), SIDEWAYS)


def inner_wing(side):
    """Seen from the driver's side; `side` picks the table. The arch over the wheel, the wall outside it and the flange beside the hood."""
    arch = line(M.WING_ARCH[side])
    rise = line([(z, *v) for z, v in M.WING_RISE[side].items()])
    rail = lambda z: float(R.top_y(max(z, 1040)))
    wall_x = line(M.WING_WALL_X[side])
    across = lambda at: np.concatenate([np.linspace(M.WING_X[0], M.WING_X[-1], 38), [float(wall_x(at))]])
    rows, x = [], across(1060)
    section = lambda at, x=x: rail(at) + .4 + (float(arch(at)) - rail(at) - .4) * line(list(zip(M.WING_X, [float(v) for v in rise(at)])))(x) + np.where(x > M.WING_X[-1], 6, 0)
    first, low = section(1060), M.WING_FLANK[-1][0]
    for s in np.linspace(0, .96, 16):                                              # behind the wheel, from below; beside the rail it stands off the toe panel
        y = low + (first - low) * s
        rows.append(np.stack([x, y, flank_z(y) + (1060 - flank_z(first)) * s ** 3 + 46 * (1 - step(x - 430, 74)) * (1 - s * s)], 1))
    for at in np.unique(np.concatenate([spread((1060, 1190, 10), (1190, 1430, 6), (1430, M.WING_TO, 14)), [a for a, _ in M.WING_ARCH[side]]])):
        x = across(at)
        rows.append(np.stack([x, section(at, x), np.full_like(x, at)], 1))
    sheet = lighter(skin(np.array(rows), M.SHEET), .3)
    # the wall and its flange
    foot = lambda at: float(arch(at)) + 6 if at >= 1060 else float(np.interp(at, [z for _, z in M.WING_FLANK[::-1]], [y for y, _ in M.WING_FLANK[::-1]])) + 4
    zs = np.unique(np.concatenate([spread((M.WING_FROM + 42, M.WING_TO, 16)), [z for z, _ in M.WING_WALL_X[side]][1:-1]]))
    rows = []
    for at in zs:
        top = float(gutter(at)) - 2.2
        edge = max(foot(at) + 8, top - 58)
        out = float(wall_x(at))
        rows.append([(out, foot(at) + (edge - foot(at)) * s, at) for s in (0, .5, 1)] + [(M.WING_WALL_TOP_X, max(edge + 8, top - 24), at), (M.WING_WALL_TOP_X, top - 6, at), (M.WING_WALL_TOP_X + 5, top, at), (M.WING_FLANGE_X if at > 936 else 626, top, at)])                # room for the hood's rear corner
    wall = lighter(skin(np.array(rows), M.SHEET), .2)
    sx, places = M.WING_SLOTS[side]
    slots = [slab(rect(sx - 10, sx + 10, -at - 10, -at + 10, 4), 40, (0, float(gutter(at)) - 20, 0), UPRIGHT) for at in places]
    lip = skin(np.array([[(a, b + h, M.WING_TO - .5) for h in (-.4, 9, 18)] for a, b in zip(x[2:-1:4], section(M.WING_TO)[2:-1:4])]), M.SHEET)                      # welded to the lamp panel
    px, pz = M.WING_PIPES[side]
    pipe = [rod((px, 540, pz), (px, 700, pz), 8, 20)]
    return cut(join(sheet, cut(wall, cabin_block()), lip), *slots, *pipe)


def hinge_plate(side="left"):
    """The plate on the inner wing that the hood's hinge is bolted to."""
    (z0, z1), (y0, y1) = M.HINGE_PLATE["z"], M.HINGE_PLATE["y"]
    outline = rounded([(z0, y1 - 4), (z1, float(gutter(z1)) - 12), (z1 - 6, 790), (z1 - 52, y0), (z0 + 34, y0 + 4), (z0, y0 + 40)], [3, 6, 18, 26, 22, 8], 4, True)
    wall = min(M.WING_WALL_X[side][0][1], M.WING_WALL_TOP_X) - 1.2
    bead = slab(rounded([(z0 + 26, y1 - 26), (z1 - 40, y1 - 34), (z1 - 62, y0 + 26), (z0 + 44, y0 + 28)], 16, 4, True), 5, (wall - 2, 0, 0), SIDEWAYS)
    plate = cut(join(slab(outline, 2.5, (wall, 0, 0), SIDEWAYS), bead), box((500, 700), (700, float(M.LEDGE[-1][1]) + 2.5), (800, M.WALL_Z + 1.5)))               # it ends on the shelf of the bulkhead
    bolts = [bolt((wall - 7, y, z), (-1, 0, 0), 8, 13, 5, 6, 18) for y, z in M.HINGE_PLATE["bolts"]]
    return join(plate, *bolts)


def battery_tray():
    (x0, x1), (z0, z1), y, rim = M.BATTERY_TRAY["x"], M.BATTERY_TRAY["z"], M.BATTERY_TRAY["y"], M.BATTERY_TRAY["rim"]

    def height(X, Z):
        edge = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z))
        rib = 0
        for a in np.linspace(z0 + 52, z1 - 52, 4):
            rib = rib + 4 * step(np.minimum(9 - np.abs(Z - a), np.minimum(X - x0 - 30, x1 - 30 - X)), 6)
        return y + rib + rim * (1 - step(edge - .5, 4))
    x = np.unique(np.concatenate([[x0, x0 + 1.5, x0 + 3, x0 + 4.5], np.linspace(x0 + 5, x1 - 5, 24), [x1 - 4.5, x1 - 3, x1 - 1.5, x1]]))
    z = np.unique(np.concatenate([[z0, z0 + 1.5, z0 + 3, z0 + 4.5], np.arange(z0 + 5, z1 - 5, 4), [z1 - 4.5, z1 - 3, z1 - 1.5, z1]]))
    tray = field(x, z, height, 1.2)
    holes = [rod((a, y - 10, b), (a, y + 12, b), 6, 16) for a in (x0 + 24, x1 - 24) for b in (z0 + 26, z1 - 26)]
    return cut(tray, *holes)


def battery_brace():
    """Web under the tray, down to the rail."""
    (x0, x1), (z0, z1), y = M.BATTERY_TRAY["x"], M.BATTERY_TRAY["z"], M.BATTERY_TRAY["y"]
    out = []
    for z in (z0 + 58, z1 - 40):
        rail = float(R.top_y(z))
        outline = [(x0 + 20, y - .3), (x1 - 12, y - .3), (x1 - 12, y - 14), (-350, rail + 3), (-402, rail + 1), (-430, y - 26), (x0 + 20, y - 14)]
        if y - rail < 24:
            outline = [(x0 + 20, y - .3), (x1 - 12, y - .3), (x1 - 12, y - 10), (-350, rail + 1.5), (-404, rail + 1), (x0 + 20, y - 10)]
        out.append(slab(outline, 1.6, (0, 0, z), np.eye(3)))
        out.append(box((x0 + 20, x1 - 12), (y - 1.6, y - .2), (z, z + 16)))
    return join(*out)


# --- radiator support ----------------------------------------------------------------------------------------------------------
rail_y, rail_z = line([(x, y) for x, y, _ in M.TOP_RAIL]), line([(x, z) for x, _, z in M.TOP_RAIL])


def top_rail():
    """The crossmember over the radiator, with the plate for the hood's lock."""
    end = M.TOP_RAIL[-1][0]
    rows = []
    front, deep = M.TOP_RAIL_FRONT, M.TOP_RAIL_DEEP
    for x in spread((-end, end, 26)):
        y, z = float(rail_y(abs(x))), float(rail_z(abs(x)))
        flat = [(z - 9, y - deep), (z + 1, y - deep), (z + 3, y), (z + 21, y + 1), (z + 26, y - 3), (front - 14, y - 6), (front - 2, y - 10), (front - 2, y - 10 - deep * .7)]
        q = rounded(flat, [0, 3, 6, 5, 5, 5, 5, 0], 3)
        rows.append([(x, b, a) for a, b in q])
    bar = lighter(skin(np.array(rows), 1.2), .15)
    p = M.LATCH_PLATE
    half, y, (z0, z1), (hx, hz, hr) = p["half"], p["y"], p["z"], p["hole"]
    outline = rounded([(-half, -z0), (half, -z0), (half * .8, -z1 + 26), (half * .35, -z1), (-half * .35, -z1), (-half * .8, -z1 + 26)], [4, 4, 14, 18, 18, 14], 4, True)
    plate = slab(outline, 2, (0, y - 2, 0), UPRIGHT)
    plate = join(plate, turned([(hr, -1), (hr + 12, -1), (hr + 9, 2.4), (hr, 2.4)], (hx, y, hz), UP, 32), box((-half, half), (y - 2, float(rail_y(0)) - 24), (front - 4, front - 2.2)))
    holes = [rod((hx, y - 20, hz), (hx, y + 20, hz), hr, 32)] + [rod((s * 52, y - 20, 1836), (s * 52, y + 20, 1836), 5, 14) for s in (1, -1)]
    x, z, r = M.TOP_HOLE
    holes.append(rod((x, 700, z), (x, 800, z), r, 28))
    pads = [slab(rounded([(x - 46, -1800), (x + 46, -1800), (x + 46, -1772), (x - 46, -1772)], 9, 3, True), 3, (0, float(rail_y(abs(x))) - 4.5, 0), UPRIGHT) for x in (-430, -215, 215, 500)]      # [s] raised pads for bolts and rubber stops
    return cut(join(bar, plate, *pads), *holes)


def lamp_panel():
    """Panel with the headlamp's opening, and the upright that the radiator is bolted to."""
    x0, x1, y0, y1 = M.LAMP_PANEL
    a, b, c, d, r = M.LAMP_OPENING
    z = M.LAMP_PANEL_Z
    hole = rect(a, b, c, d, r, 5)
    panel = slab(rect(x0, x1, y0, y1, 5), 1.2, (0, 0, z), np.eye(3), [hole])
    grow = np.array(rect(a - 5, b + 5, c - 5, d + 5, r + 4, 5))
    ring = lambda q, at: np.column_stack([q, np.full(len(q), at)])
    collar = loft([ring(grow, z - 7), ring(grow, z + .6)]) - loft([ring(hole, z - 9), ring(hole, z + 2)])
    top = box((x0, x1), (y1 - 1.2, y1), (z - 16, z + 1))
    low = box((x0, x1), (y0, y0 + 1.2), (z - 16, z + 1))
    outer = slab(rect(z - 92, z + 1, y0, y1, 6), 1.2, (x1, 0, 0), SIDEWAYS)                     # back to the inner wing
    u = M.RADIATOR_SIDE_X
    (z0, z1), (ya, yb) = M.RADIATOR_SIDE["z"], M.RADIATOR_SIDE["y"]
    side = slab(rounded([(z0, yb), (z1, yb), (z1, ya + 15), (1838, ya + 11), (1838, ya - 5), (z1 - 6, ya), (z0 + 40, ya), (z0, ya + 70)], [4, 4, 5, 3, 1, 6, 16, 16], 4, True), 1.4, (u + 1.4, 0, 0), SIDEWAYS)
    ears = [box((u - 14, u + .5), (y - 16, y + 16), (1712, 1713.6)) for y in (470, 690)]
    link = slab([(u, 0), (u + 1.4, 0), (x0 + 1, z - z1 + .8), (x0, z - z1 + 2)], y1 - 562, (0, 562, z1), np.stack([(1.0, 0, 0), (0, 0, 1.0), (0, -1.0, 0)], 1))
    link = link.translate((0, 562 - link.bounding_box()[1], 0))
    foot = box((u - 1, u + 26), (ya, ya + 1.6), (z1 - 60, z1 - 8), 3)
    cuts = [rod((u - 10, 610, 1768), (u + 10, 610, 1768), 22, 32), rod((u - 10, 500, 1764), (u + 10, 500, 1764), 21, 28)] + [rod((u - 7, y, 1700), (u - 7, y, 1720), 4.2, 14) for y in (470, 690)]
    cuts += [rod((676, y, z - 20), (676, y, z + 6), 6, 16) for y in (590, 700)]
    return cut(join(panel, collar, top, low, outer, side, link, foot, *ears), *cuts)


def lower_beam():
    """Crossmember under the radiator: an upright wall with three sunken openings, and on its upper edge a tray with ovals that rises to the skirt."""
    w, holes = M.BEAM_WALL, M.BEAM_OPENINGS
    (y0, y1), z, out, t = w["y"], w["z"], w["out"], 1.4
    front = np.stack([(1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)], 1)
    (a, b), r, rim = holes["y"], holes["r"], holes["rim"]
    wall = slab(rect(-out, out, y0, y1, 6), t, (0, 0, z - t), front)
    sink = 5.0                                                                                          # the openings lie so much deeper than the wall
    pockets, dents, cuts = [], [], []
    for x0, x1 in holes["x"]:
        ring = lambda by, at, x0=x0, x1=x1: np.column_stack([rect(x0 - by, x1 + by, a - by, b + by, r + by * .6, 4), np.full(20, at)])
        dents.append(loft([ring(rim - 5, z - sink), ring(rim, z + 1)]))
        pockets.append(cut(loft([ring(rim - 5 + t, z - sink - t), ring(rim + t, z - t + .2)]), dents[-1]))
        cuts.append(loft([ring(0, z - 30), ring(0, z + 30)]))
    wall = cut(join(cut(wall, *dents), *pockets), *cuts)
    # the tray: along its ends the rear edge comes forward, and there it is flat
    profile, ends, half = line(M.BEAM_TRAY), line(M.BEAM_TRAY_END), M.BEAM_TRAY_OUT
    za, zb = M.BEAM_TRAY[0][0] - .7, M.BEAM_TRAY[-1][0]

    def across(U, V):
        rear = za + ends(np.abs(U))
        return U, rear + (zb - rear) * V
    tray = field(spread((-half, -248, 3), (-248, 248, 8), (248, half, 3)), np.linspace(0, 1, 30), lambda X, Z: profile(Z) - .4, t, across)
    lip = skin(np.array([[(x, float(profile(zb)) - .3 - h, zb - .4) for h in (0, 5, 10)] for x in spread((-half, half, 80))]), t)
    ovals = [slab(rect(*sorted((g * x0, g * x1)), -z1, -z0, r, 4), 90, (0, 380, 0), UPRIGHT) for x0, x1, z0, z1, r in M.BEAM_OVALS for g in (1, -1)]
    x, zs, r = M.BEAM_SCREW
    ovals += [rod((g * x, 390, zs), (g * x, 450, zs), r, 16) for g in (1, -1)]
    ends = [box(tuple(sorted((g * half, g * (half - t)))), (float(profile(1890.0)) + .5, float(profile(1890.0)) + 26), (1884, 1928)) for g in (1, -1)]           # welded to the rails' ends
    return join(wall, cut(tray, *ovals), lip, *ends)


def front_arm():
    """Arm from the front rail to the bumper: a channel in the end of the rail with a plate inside the bumper."""
    a = M.FRONT_ARM
    (x0, x1), (y0, y1), (z0, z1), (p0, p1, q0, q1) = a["x"], a["y"], a["z"], a["plate"]
    section = lambda z, low: np.column_stack([q := rounded([(x1, y1), (x0, y1), (x0, low), (x1, low)], [0, 5, 5, 0], 3), np.full(len(q), z)])
    arm = skin(np.array([section(z0, y0), section(a["rise"][0], y0), section(z1 - 2, a["rise"][1])]), 3)
    plate = slab(rect(p0, p1, q0, q1, 6), 3, (0, 0, z1 - 3), np.eye(3))
    web = slab([(z1 - 80, y1 - 1), (z1 - 3, y1 - 1), (z1 - 3, q1 - 4), (z1 - 24, q1 - 4)], 3, (x0 + 3, 0, 0), SIDEWAYS)                 # it rises to the plate, as in the drawing
    holes = [slab(slot((x, (q0 + q1) / 2 - 9), (x, (q0 + q1) / 2 + 9), 5.5), 12, (0, 0, z1 - 8), np.eye(3)) for x in (p0 + 22, p1 - 22)]
    bolts = [bolt((M.FRONT_RAIL[-1][3] - .3, (y0 + y1) / 2, z), (-1, 0, 0), 10, 17, 6.5, 14, 24) for z in M.FRONT_ARM_BOLTS]
    return join(cut(join(arm, plate, web), *holes), *bolts)


def parts():
    note = "Rail edge, slope, arch and outer wall on the scan, about 5 mm where it is bare and 15 mm behind tanks and hoses; behind the wheel it is estimated"
    yield from pair("inner-wing", "Inner wing", "Guardapolvo delantero", inner_wing("left"), STEEL, "scan", note, (.20, .22, .08), 6, ([(36, "3"), (19, "2")], [(36, "2"), (19, "1")]), "wings-arches", mirrored(inner_wing("right")))
    plate = hinge_plate()
    other = mirrored(hinge_plate("right"))
    yield Part("hood-hinge-plates", "Plates for the hood hinges", "Soportes de bisagra de capó", join(plate, other), STEEL, "drawing", "Outline from the catalogue's drawing, on the wall that the scan shows; front edge and the hinge's two bolts placed in 162136", (0, .40, .06), 4, [(36, "4"), (36, "5")])
    yield Part("battery-tray", "Battery tray with its brace", "Bandeja de batería con refuerzo", join(battery_tray(), battery_brace()), STEEL, "scan", "Set under the battery that the scan shows; the tray itself is hidden, the brace down to the rail is estimated", (-.12, .46, .14), 3, [(36, "6"), (36, "7")])
    yield Part("radiator-support-top", "Crossmember over the radiator", "Travesaño superior de radiador", top_rail(), STEEL, "scan", "Edges, height and the lock's plate on the scan", (0, .26, .36), 3, [(25, "2"), (24, "2")])
    yield from pair("radiator-support", "Lamp panel and radiator mounting", "Placa de montaje de radiador y faro", lamp_panel(), STEEL, "drawing", "Form from the catalogue's drawing, set between radiator, headlamp and inner wing", (.12, .02, .40), 4,
                    ([(25, "4"), (25, "1")], [(25, "3"), (25, "1")]))
    yield Part("radiator-support-bottom", "Crossmember under the radiator, with its tray", "Travesaño inferior de radiador", lower_beam(), STEEL, "scan",
               "Its three openings, six ovals and edges triangulated through the slots of the skirt in four photos: 2 mm in height, 15 in depth. What lies behind it and its end plates are hidden and left out", (0, -.20, .34), 4, [(25, "5"), (24, "5")])
    arm = front_arm()
    yield Part("front-bumper-arms", "Arms of the front bumper", "Brazos de paragolpe delantero", join(arm, mirrored(arm)), STEEL, "scan", "Underside and both edges triangulated in three photos, through the notch in the skirt, 2 pixels; height and end plate from the catalogue's drawing", (0, -.04, .56), 2, [(28, "20")])
