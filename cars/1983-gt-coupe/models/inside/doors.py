"""Everything on and in the two doors, and round their openings. Built for the driver's side and mirrored for the passenger's."""
import numpy as np

import measurements as M
from part import Part
from room import skin_x
from shapes import (Frame, area, as_solid, ball, box, curve, cylinder, disc, ease, grown, hexagon, hull, join, loft, merge, outline, plate, rect, resample, rod, round_corners,
                    screw, skin, slot, smooth, soft_max, sweep, tube, turned, unit, vec)

SIDE = Frame((M.DOOR_TRIM_X, 0, 0), x=(0, 0, 1), y=(0, 1, 0))       # x along the car, y up, z into the cabin; the trim's face is z = 0
IN = -(M.DOOR_DEEP - M.DOOR_TRIM_X)                                 # the bodywork's door begins here


# --- Trim --------------------------------------------------------------------------------------------------------------------
def trim_shape():
    return outline(M.DOOR_TRIM[::-1], M.DOOR_TRIM_ROUND[::-1], 4)


def padding(upper, lower, height):
    """Rounded vinyl between two welds. Crown and rolled edges estimated from 162309 and 162435."""
    def edge(points):
        line = smooth(points, 10)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        return np.column_stack([np.interp(np.linspace(0, d[-1], int(d[-1] / 40) + 2), d, v) for v in line.T])

    a, b = edge(upper), edge(lower)
    n = max(len(a), len(b))
    def match(line):
        return np.column_stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(line)), v) for v in line.T])

    rows = []
    for top, bottom in zip(match(a), match(b)):
        span = np.linalg.norm(top - bottom)
        roll = min(.42, 16 / span)
        profile = [(0, -1), (0, .2), (.12 * roll, .46), (.36 * roll, .72), (roll, .92)]
        section = profile + [(.5, 1)] + [(1 - t, h) for t, h in profile[::-1]]
        rows.append([(*((1 - t) * top + t * bottom), max(-1, h * height)) for t, h in section])
    return as_solid(loft(rows))


def trim():
    z0, z1, y0, y1 = M.INSIDE_HANDLE
    s0, s1, s2, s3 = M.SPEAKER
    shape = trim_shape() - rect(z0 + 2, z1 - 2, y0 + 2, y1 - 2, 6) - rect(s0 + 6, s1 - 6, s2 + 6, s3 - 6, 4)
    body = [plate(shape, -M.DOOR_TRIM_THICK, 0, 1.2)]
    keep = trim_shape() - rect(z0 - 5, z1 + 5, y0 - 5, y1 + 5, 6) - rect(s0 - 1, s1 + 1, s2 - 1, s3 + 1, 4) - disc(17, M.WINDER, 24)
    # Between the measured welt lines the broad panels puff out. Leave the welds recessed.
    _, middle, foot = M.DOOR_BANDS
    pads = [padding(*edges, h) for edges, h in zip(M.DOOR_BANDS, (7, 5, 7))]
    pads += [padding([(-474, 831), (534, 831)], [(-474, 794), (310, 785), (380, 786), (534, 793)], 8),
             padding([(-475, 758), (-234, 753), (187, 748), (352, 748), (400, 722)],
                     [(-475, 690), (-206, 672), (140, 668), (405, 663)], 10),
             padding([(z, y - 2) for z, y in middle[1]], [(z, y + 3) for z, y in foot[0]], 9),
             padding([(z, y - 3) for z, y in foot[1]], [(-478, 416), (410, 392)], 6)]
    body.extend(pad ^ plate(keep, -2, 14) for pad in pads)
    return SIDE.put(join(*body))


def rail():
    """The varnished wooden rail on top of the trim. It isn't original."""
    z0, z1 = M.DOOR_RAIL["z"]
    section = round_corners(M.DOOR_RAIL["section"], (3, 12, 12, 12, 12, 6, 2, 0, 0, 0), 3)
    body = Frame((0, 0, z0), x=(1, 0, 0), y=(0, 1, 0)).put(plate(outline(section), 0, z1 - z0, 3, 3))
    cut = Frame((600, 0, 0), x=(0, 0, 1), y=(0, 1, 0)).put(plate(outline([(546, 820), (500, 915), (494, 930), (600, 930), (600, 820)]), -200, 0))       # its front end slants with the pillar
    screws = [Frame((667.5, y, z), z=(-1, 0, 0)).put(screw(5, 1)) for z, y in M.DOOR_RAIL_SCREWS]
    return merge(body - cut, *screws)


def armrest():
    a = M.ARMREST
    (z0, z1), step, (y0, y1, y2, y3), (pad_out, grip_out) = a["z"], a["step"], a["y"], a["out"]

    def field(p):
        q = SIDE.local(p)
        z, y, w = q.T
        # lower half, which runs on as the grip
        half = np.interp(z, [z0, z0 + 40, step, step + 20, z1], [pad_out - 10, pad_out, pad_out, grip_out, grip_out])
        low = np.interp(z, [z0, z0 + 60, step, z1], [y0 + 4, y0, y0 + 2, y0 + 2])
        high = np.interp(z, [z0, step, step + 24, z1 - 20, z1], [y1, y1, y2, y2 - 3, y2 - 2])
        shell = soft_max(np.maximum(w - half, -w - 2), np.maximum(y - high, (low + .22 * np.maximum(30 - w, 0) - y)), 9)
        shell = soft_max(shell, np.maximum(z0 - z, z - z1), 18)
        gap = np.maximum(np.maximum(step + 16 - z, z - z1 + 24), np.maximum(w - (grip_out - 21), y - 700))       # the hand reaches behind the grip
        shell = soft_max(shell, -np.maximum(gap, -(y - 500)), 6)
        # the pad on top
        top = y3 - 20 * ease((z - 50) / 62) - 12 * ease((z0 + 34 - z) / 34) - .16 * np.maximum(w - 34, 0) - .10 * np.maximum(16 - w, 0)
        pad = soft_max(np.maximum(w - pad_out - .5, -w - 2), y - top, 22)
        pad = np.maximum(soft_max(pad, np.maximum(z0 - z, z - step - 12), 26), y1 + 1.6 - y)
        seam = np.maximum(np.maximum(w - pad_out + 3, y1 - 4 - y), np.maximum(y - y1 - 5, np.maximum(z0 + 5 - z, z - step)))
        return np.minimum(np.minimum(shell, pad), np.maximum(seam, -w))
    return skin(field, (M.DOOR_TRIM_X - pad_out - 8, y0 - 10, z0 - 8), (M.DOOR_TRIM_X + 6, y3 + 10, z1 + 8), 2.9, 3000)


def inside_handle():
    """The cup in the trim with the lever that you pull."""
    z0, z1, y0, y1 = M.INSIDE_HANDLE
    rim = plate(rect(z0 - 4, z1 + 4, y0 - 4, y1 + 4, 8) - rect(z0 + 1.5, z1 - 1.5, y0 + 1.5, y1 - 1.5, 5), -1, 3, 1.6)
    cup = plate(rect(z0, z1, y0, y1, 6), -27, 1) - plate(rect(z0 + 2, z1 - 2, y0 + 2, y1 - 2, 5), -25, 4)
    c = (y0 + y1) / 2
    lever = hull(box(z0 + 12, z0 + 20, y0 + 5, y1 - 5, -14, -8, 1), box(z0 + 30, z1 - 26, y0 + 5, y1 - 5, -7, -2, 1.5))
    lever = join(lever, box(z0 + 12, z0 + 18, y0 + 5, y1 - 5, -24, -9), box(z1 - 28, z1 - 23, y0 + 5, y1 - 5, -12, -1.5, 1), rod((z0 + 15, y0 + 2, -12), (z0 + 15, y1 - 2, -12), 3, 10))
    arm = box(z0 + 6, z0 + 11, c - 5, c + 5, -38, -26, .6)
    return SIDE.put(join(rim, cup, lever, arm))


def winder(turn):
    """The window crank. turn: degrees from straight forwards, upwards positive."""
    long = M.WINDER_HANDLE["long"]
    hub = turned([(0, 1), (15, 1), (16, 3.6), (14, 7), (11.6, 12), (10.4, 15.6), (0, 15.6)], 32)
    arm = plate(outline([(-4, -10), (22, -9), (long, -7), (long, 7), (22, 9), (-4, 10)], (6, 4, 6.8, 6.8, 4, 6), 5), 0, 5.4, 1.8) - plate(slot((26, 0), (long - 18, 0), 3.6), 3, 8)
    ribs = [box(28 + 8 * i, 30 + 8 * i, -3.4, 3.4, 2.4, 4.4) for i in range(6)]
    bent = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [.10, 0, 1, 9]])                # it leans away from the door
    pin = cylinder(6.6, 13, 24, 20).translate((long - 7, 0, 0))
    chrome = join(hub, join(arm, *ribs).transform(bent), pin).rotate((0, 0, turn)).translate((*M.WINDER, 0))
    return SIDE.put(chrome)


def winder_knob(turn):
    long = M.WINDER_HANDLE["long"]
    knob = turned([(0, 23), (10, 23), (13.4, 27), (13.8, 38), (12.6, 41.5), (9.6, 42.4), (9.2, 41.4), (0, 41.4)], 32)
    return SIDE.put(knob.translate((long - 7, 0, 0)).rotate((0, 0, turn)).translate((*M.WINDER, 0)))


# --- Speakers --------------------------------------------------------------------------------------------------------------------------
def speaker(bare):
    """The driver's door shows the bare speaker in its frame, the passenger's still has the ribbed cover."""
    z0, z1, y0, y1 = M.SPEAKER
    c = ((z0 + z1) / 2, (y0 + y1) / 2)
    if bare:
        frame = plate(rect(z0, z1, y0, y1, 4) - rect(z0 + 5, z1 - 5, y0 + 5, y1 - 5, 3), 0, 13, 2)
        base = plate(rect(z0 + 4, z1 - 4, y0 + 4, y1 - 4, 3) - disc(47, c, 40), 1, 5)
        cone = turned([(0, -14), (15, -8), (17, -12), (41, 3), (46, 6), (50, 5), (51, 3), (51, 1), (43, 0), (17, -16), (0, -17)], 40)
        magnet = join(cylinder(27, -48, -26, 32, 1.5), cylinder(40, -28, -22, 32))
        basket = turned([(48, 3), (51, 3), (51, -3), (37, -26), (24, -28), (24, -25), (35, -23), (48, -3)], 40)
        screws = [screw(4, 2.4).translate((c[0] + a * 47, c[1] + b * 45, 5)) for a in (-1, 1) for b in (-1, 1)]
        return SIDE.put(merge(frame, base, *[s.translate((*c, 0)) for s in (cone, magnet, basket)], *screws))
    cover = plate(rect(z0, z1, y0, y1, 7), 0, 15, 5) - plate(rect(z0 + 4, z1 - 4, y0 + 4, y1 - 4, 5), -1, 10)
    slits = [box(z0 + 9, z1 - 9, y, y + 2.6, 9, 20) for y in np.arange(y0 + 14, y1 - 14, 5.6)]
    return SIDE.put(cover - join(*slits))


# --- Inside the door ------------------------------------------------------------------------------------------------------------------------
def regulator():
    """The window lift: a plate with the crank's pinion, a toothed sector whose arm lifts the glass, and its rail."""
    c = np.array(M.WINDER, float)
    w = -30.                                                                        # its depth behind the trim
    pivot = np.array([158., 640.])
    plate_ = plate(outline([(c[0] + 34, c[1] + 26), (c[0] - 40, c[1] + 26), (pivot[0] - 30, pivot[1] + 30), (pivot[0] - 26, pivot[1] - 30), (pivot[0] + 40, pivot[1] - 36), (c[0] + 34, c[1] - 40)], 14), w - 2, w)
    shaft = join(cylinder(5, w - 1, 1.5, 12), cylinder(17, w, w + 7, 28, 1), cylinder(12, w - 8, w - 1.8, 12)).translate((*c, 0))
    reach = float(np.linalg.norm(c - pivot))
    a0 = np.degrees(np.arctan2(*(c - pivot)[::-1]))
    teeth = []
    for a in np.arange(a0 - 40, a0 + 36, 4.):
        t = np.radians(a)
        teeth.append(plate(disc(3.4, pivot + (reach - 11) * vec(np.cos(t), np.sin(t)), 6), w - 8, w - 4))
    ring = plate(outline([pivot + r * vec(np.cos(np.radians(a)), np.sin(np.radians(a))) for r, way in ((reach - 13, 1), (reach - 30, -1)) for a in np.linspace(a0 - 42, a0 + 38, 14)[::way]]), w - 8, w - 4)
    spoke = plate(slot(pivot, pivot + (reach - 24) * vec(np.cos(np.radians(a0)), np.sin(np.radians(a0))), 13), w - 8, w - 4)
    far = np.array([-120., 838.])
    arm = plate(outline(np.vstack([*(slot(pivot, far, 9).to_polygons())])), w - 8, w - 4)
    pin = join(cylinder(9, w - 12, w - 3, 20), cylinder(6, w - 16, w - 11, 16)).translate((*pivot, 0))
    roller = cylinder(9, w - 15, w - 3, 20).translate((*far, 0))
    rail_ = box(far[0] - 150, far[0] + 170, far[1] - 11, far[1] + 11, w - 18, w - 16) + box(far[0] - 150, far[0] + 170, far[1] - 11, far[1] - 9, w - 18, w - 8) + box(far[0] - 150, far[0] + 170, far[1] + 9, far[1] + 11, w - 18, w - 8)
    spring = [tube(np.array([[pivot[0] + (3 + .9 * t) * np.cos(t), pivot[1] + (3 + .9 * t) * np.sin(t), w + 3] for t in np.linspace(0, 6 * np.pi, 60)]), 1.3, 6, bend=14)]
    screws = [hexagon(10, w, w + 5).translate((*p, 0)) for p in ((c[0] + 22, c[1] + 14), (c[0] - 28, c[1] + 16), (pivot[0] + 26, pivot[1] - 24), (pivot[0] - 16, pivot[1] + 18))]
    return SIDE.put(merge(join(plate_, shaft), join(ring, spoke, arm, *teeth), pin, roller, rail_, *spring, *screws))


def channels():
    """The guides in which the glass runs: up both edges, over the top, and the wiping strips at the sill."""
    a, b, top = M.GLASS["front"], M.GLASS["rear"], M.GLASS["top"]
    path = np.array([*[(z, y) for y, z in a], *top, *[(z, y) for y, z in b[::-1]]], float)
    line = smooth(path, 26)
    x = skin_x(line[:, 0], np.minimum(line[:, 1], 1235)) - M.GLASS["deep"]
    below = line[:, 1] < 905
    x = np.where(below, np.interp(line[:, 1], [430, 905], [776, skin_x(0, 905) - M.GLASS["deep"]]), x)
    points = np.c_[x, line[:, 1], line[:, 0]]
    middle = np.array([740, 900, 20.])
    section = [(-6.5, 0), (6.5, 0), (6.5, 9), (3.4, 9), (2.6, 3), (-2.6, 3), (-3.4, 9), (-6.5, 9)]
    glass = sweep(section, points, hint=unit((middle - points) * [.1, 1, 1]))
    z0, z1 = M.GLASS["sill"]
    z = np.linspace(z0, z1, 12)
    sx = skin_x(z, np.full(12, 905.)) - M.GLASS["deep"]
    strips = []
    for s, lip in ((-1, -7.5), (1, 7.5)):
        strips.append(sweep([(lip - 2, -10), (lip + 2, -10), (lip + 1.6, 4), (lip * .42, 8), (lip * .30, 6), (lip - 1.6, 1)], np.c_[sx, np.full(12, 909.), z], hint=(0, 1, 0)))
    return merge(glass, *strips)


def latch():
    """The lock in the rear edge of the door, with its rods to the handles, the button and the lock barrel."""
    z = M.LATCH_FACE
    f = Frame((735, 712, z), y=(0, 1, 0), z=(0, 0, -1))
    local = lambda x, y: tuple(f.local((x, y, z))[:2])
    corners = [local(*p) for p in ((697, 764), (770, 748), (762, 656), (712, 660))]
    face = plate(outline(corners if area(corners) > 0 else corners[::-1], 10), -2, 1)
    p = local(738, 706)
    guard = hull(box(p[0] - 17, p[0] + 17, p[1] - 28, p[1] + 26, 0, 5, 2), box(p[0] - 12, p[0] + 12, p[1] - 18, p[1] + 16, 6, 13, 2)) - box(p[0] - 5, p[0] + 5, p[1] - 40, p[1] + 2, 3, 20)
    case = box(p[0] - 26, p[0] + 26, p[1] - 38, p[1] + 38, -34, -1.5, 3)
    screws = [hexagon(9, 1, 4).translate((*local(*q), 0)) + cylinder(7.4, .4, 1.8, 18).translate((*local(*q), 0)) for q in M.LATCH_SCREWS]
    bolt = turned([(0, -2), (11, -2), (11, 4), (0, 4)], 20).translate((p[0], p[1] + 4, 0))
    body = f.put(join(face, guard, case, bolt, *screws))
    zi = z + 28
    bx, by, bz, high = M.LOCK_BUTTON
    hz0, hz1, hy0, hy1 = M.INSIDE_HANDLE
    rods = [[(726, 744, zi), (722, 790, zi + 20), (bx, 860, bz), (bx, by - 4, bz)],
            [(716, 700, zi), (714, 690, zi + 60), (713, 640, -300), (713, (hy0 + hy1) / 2 + 26, 0), (713, (hy0 + hy1) / 2 + 3, hz0 - 30), (722, (hy0 + hy1) / 2, hz0 + 8)],
            [(752, 735, zi), (764, 770, zi + 16), (772, 812, -446)], [(748, 728, zi + 6), (762, 760, -430), (774, 806, -380)]]
    return merge(body, *[tube(smooth(r, 14), 2.3, 8) for r in rods])


def lock_button():
    x, y, z, high = M.LOCK_BUTTON
    f = Frame((x, y, z), z=(0, 1, 0), x=(1, 0, 0))
    knob = turned([(0, 2), (4.8, 2), (4.6, 8), (5.6, high - 7), (8.2, high - 3), (8, high - .6), (6.4, high), (0, high + .4)], 24)
    ferrule = turned([(5.4, -6), (7, -6), (7, -.6), (11, -.6), (11.6, 1), (10, 2.6), (5.4, 2.6)], 24)
    return f.put(join(knob, ferrule))


def lock_barrel():
    """The barrel in which the door key turns, behind the bodywork's lock."""
    z, y, r = -446., 832., 12.
    x = float(skin_x(z, y))
    f = Frame((x - 3, y, z), z=(-1, -.0, 0), y=(0, 1, 0))
    return f.put(join(cylinder(r, 0, 33, 24, 1), cylinder(r + 2.6, 2, 6, 24), cylinder(7, 32, 38, 16), box(-3.2, 3.2, -4, 22, 37, 39.4, .8), *[box(-14.4, 14.4, -2, 2, 7, 9)]))


# --- On the body ------------------------------------------------------------------------------------------------------------------------------
def striker():
    s = M.STRIKER
    f = Frame((*s["pin"], s["z"]), y=(0, 1, 0), z=(0, 0, 1))
    pin = join(cylinder(7.6, 0, 26, 20), cylinder(13, 0, 6, 6), plate(disc(15, (0, 0), 24) - rect(-20, 20, 9, 20), 24, 28.5, 1.4))
    plate_ = plate(rect(-19, 19, -26, 60, 5), -2, .6)
    u, v = s["block"][0] - s["pin"][0], s["block"][1] - s["pin"][1]
    block = box(u - 23, u + 21, v - 13, v + 13, 0, 25, 3)
    pads = [box(u + q - 6, u + q + 6, v - 9, v + 8, 22, 28.5, 2.4) for q in (-11, 9)]
    return f.put(join(pin, plate_, block, *pads))


def hinge(y):
    """One hinge: a leaf on the pillar, a leaf in the door and the pin between them, on the axis about which the bodywork's door turns."""
    x, z = 806., 672.
    f = Frame((x, y, z), z=(0, 1, 0), x=(-1, 0, 0))                                          # x into the car, y = z cross x
    eye = join(cylinder(9, -34, 34, 24), cylinder(5.4, -41, 41, 16), cylinder(8, 36, 40, 16), cylinder(8, -40, -36, 16))
    pillar = join(hull(box(-3, 3, -4, 4, -11, 11), box(28, 32, 22, 26, -24, 24)), box(26, 64, 20, 25, -30, 30, 1))
    door = join(hull(box(-3, 3, -4, 4, 13, 32), box(18, 22, -34, -30, -8, 34)), hull(box(-3, 3, -4, 4, -32, -13), box(18, 22, -34, -30, -34, 8)), box(16, 58, -36, -31, -34, 34, 1))
    way = f.axes.T @ np.array([0, 0, 1.])
    pillar, door = (pillar, door) if way[1] > 0 else (pillar.mirror((0, 1, 0)), door.mirror((0, 1, 0)))
    bolts = []
    for s, sheet in ((1, 25), (-1, 36)):
        for u in ((36, 54) if s > 0 else (28, 46)):
            for w in (-16, 16):
                b = join(hexagon(13, 0, 5.5), cylinder(9, -.5, 1, 20))
                n = vec(0, s * np.sign(way[1]), 0)
                bolts.append(Frame((u, n[1] * sheet, w), z=n).put(b))
    return f.put(join(eye, pillar, door, *bolts))


def switch():
    """The push button of the interior lamp, in the front pillar."""
    x, y, z = M.DOOR_SWITCH
    f = Frame((x, y, z), z=M.DOOR_SWITCH_WAY, y=(0, 1, 0))
    boot = turned([(0, 15), (4.4, 14), (6, 10), (7.6, 9), (7, 6), (9.4, 5), (9, 2.6), (13, 2), (13, 0), (0, 0)], 24)
    return f.put(join(boot, cylinder(7, -26, .5, 20), cylinder(3, -34, -25, 12)))


def seal():
    """The rubber strip round the opening: a clip over the flange of the body, with a soft tube on its outer side."""
    corners = [M.SEAL_ROUND.get(i, 0) for i in range(len(M.SEAL_LINE))]
    ring = round_corners(M.SEAL_LINE, corners, 6)
    ring = resample(np.vstack([ring, ring[:1]]), 24.)[:-1]
    x = curve(M.SEAL_X)(ring[:, 1])
    on = unit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0))
    away = np.c_[on[:, 1], -on[:, 0]]
    away *= np.sign(((ring - ring.mean(0)) * away).sum(1).mean())
    tube_ = [(8 + 8.6 * np.cos(t), 15.4 + 8.6 * np.sin(t)) for t in np.radians(np.arange(200, 340 - 361, -40))]
    section = [(7, -4), (-10, -4), (-13, -1.5), (-13, 3.5), (-9, 6), *tube_, (9, 5.6), (7, 4), (7, 1.7), (-8.6, 1.7), (-8.6, -1.3), (7, -1.3)]          # (away from the opening, outwards)
    rows = [[(x_ + b, y + w[1] * a, z + w[0] * a) for a, b in section] for x_, (z, y), w in zip(x, ring, away)]
    return merge(loft(rows, closed_path=True), crease=60)


def sill_plate():
    """The ribbed plate that holds down the edge of the carpet along the sill."""
    line, (z0, z1), (y, z) = np.array(M.SILL_PLATE["line"], float), M.SILL_PLATE["z"], M.SILL_PLATE["screw"]
    on = unit(np.gradient(line, axis=0))
    back = line + np.c_[-on[:, 1], on[:, 0]] * 1.6
    strip = plate(outline(np.vstack([line, back[::-1]]) if area(np.vstack([line, back[::-1]])) > 0 else np.vstack([line, back[::-1]])[::-1]), z0, z1)
    return merge(strip, Frame((667.4, y, z), z=(-1, 0, 0)).put(screw(4.2, 1.6)))


def cowl_trim():
    """The board that covers the side of the footwell, between the door and the bulkhead."""
    shape = outline(M.COWL_TRIM if area(M.COWL_TRIM) > 0 else M.COWL_TRIM[::-1])
    f = Frame((M.COWL_TRIM_X, 0, 0), x=(0, 0, 1), y=(0, 1, 0))                                           # z points to the car's middle
    return f.put(join(plate(shape, -3, 0, .8), screw(4.6, 1.8).translate((*M.COWL_TRIM_SCREW, 0))))


def mirror_control():
    """A chromed cup in the front corner of the window, with the little lever that turns the mirror outside."""
    f = Frame(M.MIRROR_CONTROL, y=(0, 1, 0), z=(-1, 0, 0))
    cup = turned([(0, -1), (18.4, -1), (18.6, 1.6), (17.8, 4.4), (16, 6.2), (14.2, 6.4), (12.6, 5), (11.4, 2), (9, .8), (0, .4)], 40)
    tip = vec(-2.5, -2.5, 19)                                    # leaning back towards the driver
    lever = join(rod(vec(0, 0, 0), tip, 2.3, 12), ball(tip, 5.4, 20), cylinder(6, 0, 2.4, 20, 1))
    return f.put(cup), f.put(lever)


def parts():
    for side in ("driver", "passenger"):
        s = 1 if side == "driver" else -1
        lr, es = ("left", "izquierda") if s > 0 else ("right", "derecha")
        own = (lambda m: merge(m)) if s > 0 else (lambda m: merge(m).mirrored())
        turn = M.WINDER_HANDLE["turn"][side]
        both = "; seen from both sides of the car, " + ("this one in photos 162312 and 162453" if s > 0 else "this one on the open door in six photos")
        yield Part(f"door-trim-{lr}", f"Door trim panel, {lr}", f"Panel tapizado de puerta {es}", own(trim()), "black vinyl", "scan", "outline and seams measured, 3 to 5 mm; padding depth estimated from 162309" + both, [(63, "43")], id="door-trim", door=side)
        yield Part(f"door-rail-{lr}", f"Wooden door rail, {lr}", f"Baguette de madera de puerta {es}", own(rail()), "varnished wood", "scan", "measured, 4 mm; solid wood, not an original part" + both, [(63, "49")], id="door-rail", door=side)
        cup, lever = mirror_control()
        yield Part(f"door-mirror-control-{lr}", f"Mirror control, {lr}", f"Comando del espejo exterior {'izquierdo' if s > 0 else 'derecho'}", {"chromed metal": own(cup), "black plastic": own(lever)}, "chromed metal", "scan", "measured on the driver's side in four photos, 8 mm; on the passenger's seen in one", id="door-mirror-control", door=side)
        yield Part(f"door-armrest-{lr}", f"Armrest, {lr}", f"Apoyabrazo {'izquierdo' if s > 0 else 'derecho'}", own(armrest()), "black vinyl", "scan", "measured, 4 mm" + both, [(63, "36")], id="door-armrest", door=side, crease=55)
        yield Part(f"door-inside-handle-{lr}", f"Inside door handle, {lr}", f"Manija interior de puerta {es}", own(inside_handle()), "black plastic", "scan", "cup measured, 3 mm; the lever from the drawing" + both, [(71, "21"), (71, "22"), (71, "24")], id="door-inside-handle", door=side)
        yield Part(f"window-crank-{lr}", f"Window crank, {lr}", f"Manija levantavidrio {es}", own(winder(turn)), "chromed metal", "scan", "axis, length and position measured, 4 mm" + both, [(71, "4"), (71, "6")], id="window-winder", door=side)
        yield Part(f"window-crank-knob-{lr}", f"Knob of the window crank, {lr}", f"Perilla de manija levantavidrio {es}", own(winder_knob(turn)), "black plastic", "scan", "measured, 4 mm" + both, [(71, "4")], id="window-winder", door=side)
        yield Part(f"door-speaker-{lr}", f"Door speaker, {lr}" + (", without its cover" if s > 0 else " with its cover"), f"Parlante de puerta {es}", own(speaker(s > 0)), "cream plastic" if s > 0 else "black plastic", "scan", "measured, 3 mm; not an original part" + both, [(208, "9")], id="door-speaker", door=side)
        yield Part(f"window-winder-{lr}", f"Window winder mechanism, {lr}", f"Levantavidrio (máquina) {es}", own(regulator()), "zinc-plated steel", "drawing", "axis of the crank measured; plate, sector and arm from Ford's drawing", [(71, "1")], id="window-winder", door=side)
        yield Part(f"window-channels-{lr}", f"Window channels and wiping strips, {lr}", f"Colizas y burletes del vidrio, puerta {es}", own(channels()), "black rubber", "scan", "follows the glass of ../body, whose edges were measured; section from the drawing", [(63, "15"), (63, "18"), (63, "19"), (63, "50")], id="window-channels", door=side)
        yield Part(f"door-latch-{lr}", f"Door latch, rods and lock button, {lr}", f"Cerradura de puerta y varillas, {es}", own(merge(latch(), lock_button())), "steel", "scan", "its three screws and the lock button measured on the open passenger's door, 5 mm; case and rods from the drawing", [(71, "7"), (71, "16"), (71, "18"), (71, "19"), (71, "25"), (71, "26")], id="door-latch", door=side)
        yield Part(f"door-lock-barrel-{lr}", f"Lock barrel, {lr}", f"Cilindro de cerradura de puerta {es}", own(lock_barrel()), "brass", "drawing", "behind the lock of ../body, whose place was measured; shape from the drawing", [(71, "34"), (71, "37")], id="door-locks", door=side)
        yield Part(f"door-striker-{lr}", f"Door striker, {lr}", f"Tope (placa) de cerradura {es}", own(striker()), "steel", "scan", "photo 162401 on the passenger's side, 10 mm; the driver's taken to be the same", [(71, "8"), (71, "11")], id="door-striker")
        for where, y in (("upper", M.HINGES[0]), ("lower", M.HINGES[1])):
            yield Part(f"door-hinge-{where}-{lr}", f"Door hinge, {where} {lr}", f"Bisagra de puerta {'superior' if where == 'upper' else 'inferior'} {es}", own(hinge(y)), "black painted steel", "drawing", "on the axis that ../body found; height from photo 162320, shape from the drawing",
                       [(63, "3" if where == "upper" else "4"), (63, "5")], id="door-hinges")
        yield Part(f"door-switch-{lr}", f"Door light switch, {lr}", f"Interruptor de luz de puerta {es}", own(switch()), "black rubber", "drawing", "in the front pillar as in Ford's drawing, view E. On the passenger's side the photos show an empty, rusty hole there" if s < 0 else "in the front pillar as in Ford's drawing, view E; hidden by the shut door", [(196, "25")], id="door-switches")
        yield Part(f"sill-plate-{lr}", f"Sill plate, {lr}", f"Placa protectora de zócalo {'izquierda' if s > 0 else 'derecha'}", own(sill_plate()), "black plastic", "scan",
                   "section and front end measured on the driver's side in four photos, 5 mm, the rear end on the passenger's, 15 mm; taken to be alike", [(21, "16")], id="sill-plate")
        yield Part(f"cowl-side-trim-{lr}", f"Side trim of the footwell, {lr}", f"Tapizado lateral de torpedo {'izquierdo' if s > 0 else 'derecho'}", own(cowl_trim()), "black board", "scan" if s > 0 else "estimated",
                   "its edges beside the seal and over the carpet, and its screw, measured in three and four photos, 8 mm; how far it goes on forwards is estimated" if s > 0 else "hidden in the photos; taken to be like the driver's side", [(39, "13" if s > 0 else "12")], id="cowl-side-trim")
        yield Part(f"door-seal-{lr}", f"Door seal, {lr}", f"Burlete de puerta {es}", own(seal()), "black rubber", "scan", "rear edge measured on the passenger's side in two photos, 5 mm, front edge on both sides, 10 mm; along windscreen pillar and roof it follows the shut line of ../body, 25 mm", [(63, "40")], id="door-seals", crease=60)
