"""Clutch and its release mechanism, in the gearbox's frame (see gearbox.py)."""
import numpy as np

import measurements as M
from shapes import TAU, ball, bolt, box, cut, cylinder, loft, outline, put, rays, ring_points, rod, smooth_path, splined, swept, thinned, tube, turned, union

FACE = M.FLYWHEEL_FACE


def driven_plate():
    ro, ri, t = M.DISC_D / 2, M.DISC_IN / 2, M.DISC_T
    z = FACE + t / 2                                                     # middle of the plate
    linings = [turned([(ri, a), (ro, a), (ro, a + M.LINING_T), (ri, a + M.LINING_T)], 54) for a in (FACE, FACE + t - M.LINING_T)]
    grooves = [box(ri - 2, ro + 2, -.9, .9, a, b).rotate((0, 0, 20 * k)) for k in range(18) for a, b in ((FACE - 1, FACE + .8), (FACE + t - .8, FACE + t + 1))]
    rivets = [cylinder(2.6, FACE + 1.2, FACE + t - 1.2, 8).translate(((ro + ri) / 2 * np.cos(a), (ro + ri) / 2 * np.sin(a), 0)) for a in np.arange(18) * TAU / 18 + .1]
    plate = tube(ri + 12, 20, z - .7, z + .7, 64)
    cheeks = [tube(62, 17, z + d - .9, z + d + .9, 56) for d in (-4.6, 4.6)]
    n = M.DISC_SPRINGS
    pockets = [box(35, 51, -12.5, 12.5, z - 9, z + 9).rotate((0, 0, 30 + 360 / n * k)) for k in range(n)]
    hub = tube(20, 11, FACE - 1.5, FACE + 21, 40) + tube(33, 18, z - 2.2, z + 2.2, 40)
    springs = []
    for q in np.radians(30 + 360 / n * np.arange(n)):
        a = np.linspace(0, 4 * TAU, 25)
        spring = swept(np.c_[6.0 * np.cos(a), 6.0 * np.sin(a), np.linspace(-11, 11, len(a))], [(1.6 * np.cos(e), 1.6 * np.sin(e)) for e in np.arange(4) * TAU / 4])
        springs.append(put(spring, (43 * np.cos(q), 43 * np.sin(q), z), (-np.sin(q), np.cos(q), 0)))
    body = union([union(linings) - union(grooves), *rivets, cut(union([plate, *cheeks]), pockets), hub, *springs])
    return body - splined(M.SPLINES, M.SPLINE_D / 2 + .15, M.SPLINE_D / 2 - 1.25, FACE - 10, FACE + 40)


def pressure_plate():
    """Cover, pressure ring and diaphragm spring, with the six bolts that hold it to the flywheel."""
    a = FACE + M.DISC_T
    back = FACE + M.COVER_DEPTH
    r = M.COVER_D / 2
    ring = turned([(74, a), (110, a), (110, a + 11), (104, a + 14), (80, a + 14), (74, a + 11)], 64)
    shell = turned([(r, FACE), (r, FACE + 2.8), (116, FACE + 2.8), (116, FACE + 31), (106, back - 8), (62, back - 4), (56, back), (50, back), (50, back - 3), (60, back - 7), (103, back - 11.5), (113, FACE + 29), (113, FACE)], 48)
    scallops = [box(112, 150, -17, 17, FACE - 1, FACE + 60).rotate((0, 0, 60 * k + 30)) for k in range(6)]
    windows = [box(100, 125, -14, 14, FACE + 12, back - 14).rotate((0, 0, 60 * k + 30)) for k in range(6)]
    f = M.FINGER_D / 2
    spring = turned([(f, back - 5), (f + 6, back - 2.8), (72, back - 13), (100, back - 22), (101, back - 24.4), (72, back - 15.6), (f + 6, back - 5.4), (f, back - 7.6)], 36)
    slots = [box(f - 5, 66, -1.6, 1.6, 0, 200).rotate((0, 0, 20 * k)) for k in range(18)] + [cylinder(4, 0, 200, 8).translate((66, 0, 0)).rotate((0, 0, 20 * k)) for k in range(18)]
    fulcrum = [cylinder(3.4, back - 18, back - 2, 8).translate((58 + 20, 0, 0)).rotate((0, 0, 40 * k + 10)) for k in range(9)]
    bc = M.COVER_BOLTS_D / 2
    holes = [cylinder(4.2, FACE - 1, FACE + 5, 14).translate((bc, 0, 0)).rotate((0, 0, 60 * k)) for k in range(6)]
    bolts = [put(bolt(8, 20, washer=16), (bc, 0, FACE + 2.8), (0, 0, -1)).rotate((0, 0, 60 * k)) for k in range(6)]
    return union([cut(shell, scallops, windows, holes), ring, spring - union(slots), *fulcrum, *bolts])


def release_bearing():
    """The thrust bearing on its carrier, which slides on the guide sleeve; the fork holds the carrier in its groove."""
    s, ro, ri, long = M.RELEASE_S, M.RELEASE_OUT / 2, M.RELEASE_IN / 2, M.RELEASE_LONG
    ring = turned([(ri + 3, s + 1), (ro - 6, s), (ro - 1, s + 3), (ro, s + 5), (ro, s + 16), (ri + 3, s + 16)], 48)
    carrier = turned([(ri, s + 3), (ri + 4, s + 3), (ri + 4, s + 16), (ro - 2, s + 16), (ro - 2, s + 21), (ri + 5, s + 21), (ri + 5, s + 31), (ro - 6, s + 31), (ro - 6, s + long), (ri, s + long)], 48)
    return union([ring, carrier])


def fork():
    """A flat pressed lever: pivot at the passenger's side, round the release bearing, out to the cable."""
    z = M.RELEASE_S + 22.5
    (px, py), (ex, ey) = M.FORK_PIVOT, M.FORK_END
    shape = outline([(px + 11, py + 9), (px + 11, py - 9), (52, -34), (0, -44), (-46, -36), (ex + 34, ey - 10), (ex - 9, ey - 11), (ex - 9, ey + 10), (ex + 34, ey + 9), (-46, 34), (0, 44), (52, 34)], 7)
    plate = shape.extrude(5).translate((0, 0, z))
    edge = (shape - shape.offset(-3.5)).extrude(11).translate((0, 0, z)) - box(ex - 20, ex + 16, -80, 40, z + 5, z + 20)
    hole = cylinder(M.RELEASE_IN / 2 + 5.6, z - 5, z + 20, 40)
    seat = [ball(8.5, (px, py, z + 2.5), 20)]
    pivot = rod(6, (px, py, z + 2), (px, py, 132), 18)
    slot = box(ex - 12, ex + 2, ey - 2.6, ey + 2.6, z - 5, z + 20)
    return union([cut(union([plate, edge]), hole, slot), *seat, pivot])


def fork_boot():
    """The rubber gaiter that closes the window round the fork."""
    z, y = M.RELEASE_S + 22.5, -23
    section = lambda w, h: outline([(-w, -h), (w, -h), (w, h), (-w, h)], 5).to_polygons()[0]
    steps = [(154.2, 33, 29), (159, 33, 29), (159.5, 27, 23), (163, 27, 23), (163.5, 30, 26), (167, 30, 26), (167.5, 24, 20), (172, 21, 17), (178, 16, 12)]
    outer = loft([(d, rays(section(w, h))) for d, w, h in steps])
    inner = loft([(d + (-1 if k == 0 else 1 if k == len(steps) - 1 else 0), rays(section(w - 2.6, h - 2.6))) for k, (d, w, h) in enumerate(steps)])
    turn = np.array([[0, 0, -1.0, 0], [1, 0, 0, y], [0, -1.0, 0, z - 6]])
    return (outer - inner).transform(turn)


def cable():
    """From the fork over its loop beside the engine to the bulkhead, in the car's frame. A sleeve covers its rear half."""
    first, lug = (M.gearbox_to_car(p)[0] for p in ((M.FORK_END[0], M.FORK_END[1], M.RELEASE_S + 22.5), M.CLUTCH_LUG))
    way = smooth_path([lug, *M.CLUTCH_CABLE], 8)
    pull = (lug - first) / np.linalg.norm(lug - first)
    thin, thick, end = M.CLUTCH_SHEATH
    at = int(np.linalg.norm(way - np.array(M.CLUTCH_SLEEVE[0], float), axis=1).argmin())
    back = way[-1] + (way[-2] - way[-1]) / np.linalg.norm(way[-2] - way[-1]) * M.CLUTCH_SLEEVE[1]
    return union([rod(1.6, first - 14 * pull, way[0], 8), rod(4.6, first - 16 * pull, first - 6 * pull, 12), rod(3.6, way[0] - 26 * pull, way[0], 12), rod(4.6, way[0] - 6 * pull, way[2], 12), rod(7.5, way[0] + 6.5 * pull, way[0] + 20 * pull, 6),
                  *[swept(thinned(p, .15), ring_points(r, 12)) for p, r in ((way[2:at + 2], thin), (way[at:], thick))], rod(thick + 1, way[at] - (way[at + 1] - way[at]) * .3, way[at] + (way[at + 1] - way[at]) * .3, 16),
                  rod(end, way[-1], back, 18), rod(end + 1.6, back, back + (way[-1] - back) * .08, 18)])
