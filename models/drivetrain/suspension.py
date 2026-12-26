"""Rear suspension: arms, springs, shock absorbers, anti-roll bar and bump rubbers.

Arms are drawn lying along z from the axle (0) to the body, x across them, y up; arm_place() puts them in the car.
Everything else is drawn in the car's frame, for the driver's side.
"""
import numpy as np

import measurements as M
from shapes import TAU, bolt, box, cut, cylinder, frame, hexagon, hull, nut, outline, prism, put, ring_points, rod, swept, tube, turned, union, wire

LOW_REAR, LOW_FRONT = np.array(M.LOWER_REAR), np.array(M.LOWER_FRONT)
LOW_LENGTH = float(np.linalg.norm(LOW_FRONT - LOW_REAR))
UP_REAR = np.array(M.AXLE_AT) + M.EAR
UP_WAY = np.array(M.UPPER_WAY) / np.linalg.norm(M.UPPER_WAY)
UP_FRONT = UP_REAR + M.UPPER_LENGTH * UP_WAY
SIDEWAYS = np.array([[0, 0, 1.0, 0], [0, 1, 0, 0], [-1, 0, 0, 0]])        # drawn in (-z, y), given depth across x


def _side(points, by=0):
    """An outline drawn in (z, y) as a flat shape that prism() and this matrix put upright."""
    return outline([(-z, y) for z, y in points], by)


def lower_arm():
    """A pressed channel, open below at its ends, with a dished seat for the spring."""
    n, w, t = LOW_LENGTH, M.LOWER_WIDTH / 2, 3.0
    seat = n * (1 - M.SPRING_SHARE)
    top = [(-30, 12), (-20, 28), (0, 35), (22, 31), (62, 9), (seat - 48, 3), (seat + 60, 6), (n - 70, 14), (n - 25, 27), (n, 31), (n + 21, 22), (n + 29, 4)]
    low = [(n + 25, -14), (n + 8, -27), (n - 30, -28), (n - 90, -34), (281, -40), (200, -36), (140, -32), (62, -31), (20, -31), (-14, -31), (-29, -14)]
    shape = _side(top + low, 5)
    outer = shape.extrude(2 * w).translate((0, 0, -w)).transform(SIDEWAYS)
    inner = shape.offset(-t).extrude(2 * (w - t)).translate((0, 0, -w + t)).transform(SIDEWAYS)
    inner = union([inner, inner.translate((0, -8, 0)), inner.translate((0, -30, 0))])        # open below, catalogue p. 137
    lip = (shape ^ _side([(-40, -60), (n + 40, -60), (n + 40, -20), (-40, -20)])).extrude(2 * w + 16).translate((0, 0, -w - 8)).transform(SIDEWAYS)
    skin_only = lip - (shape.offset(-t)).extrude(2 * w + 40).translate((0, 0, -w - 20)).transform(SIDEWAYS)
    skin_only = (skin_only - box(-w + t, w - t, -80, 0, -50, n + 50)) ^ box(-w - 8, w + 8, -60, -24, 40, n - 45)
    body = union([outer - inner, skin_only])
    slot = box(-w + t, w - t, -70, -10, -40, 42), box(-w + t, w - t, -70, -10, n - 40, n + 40)
    ends = [box(-w + t, w - t, 12, 60, -40, -12), box(-w + t, w - t, 6, 60, n + 14, n + 40)]
    plate = prism(outline([(-30, -62), (30, -62), (52, -34), (52, 34), (30, 62), (-30, 62), (-52, 34), (-52, -34)], 6), 0, 3).transform(np.array([[1.0, 0, 0, 0], [0, 0, 1, 4], [0, -1, 0, seat]]))
    cone = put(turned([(21, 0), (M.SPRING_SMALL - M.SPRING_WIRE / 2 - .6, 0), (M.SPRING_SMALL - M.SPRING_WIRE / 2 - .6, 11), (26, 15), (21, 15)], 40), (0, 5, seat), (0, 1, 0), (1, 0, 0))
    hole = put(cylinder(21, -10, 60, 40), (0, 0, seat), (0, 1, 0), (1, 0, 0))
    bar = []
    for y, z in M.BAR_BOLTS:                                                # the anti-roll bar's brackets
        along = (LOW_REAR[2] - z) / (LOW_REAR[2] - LOW_FRONT[2])
        at = y - (LOW_REAR[1] + along * (LOW_FRONT[1] - LOW_REAR[1])), along * n
        bar.append(rod(5.3, (-60, *at), (60, *at), 14))
    eyes = [rod(24.5, (-w, 0, 0), (w, 0, 0), 40), rod(21.5, (-w, 0, n), (w, 0, n), 40)]
    sleeves = [e - rod(r, (-60, 0, z), (60, 0, z), 40) for e, r, z in ((eyes[0], 22.0, 0), (eyes[1], 19.0, n))]
    tools = [*slot, *ends, *bar, rod(22.0, (-60, 0, 0), (60, 0, 0), 40), rod(19.0, (-60, 0, n), (60, 0, n), 40), hole]
    return union([cut(union([body, plate]), *tools), *sleeves, cone])


def lower_place(side):
    way = (LOW_FRONT - LOW_REAR) / LOW_LENGTH * [side, 1, 1]
    return frame(LOW_REAR * [side, 1, 1], way, (1, 0, 0))


def _bush(at, axis, half, outside, bolt_from, bolt_to, size=12.0, x=None):
    """Rubber between two steel sleeves, with its bolt, washer and nut."""
    at, axis = np.asarray(at, float), np.asarray(axis, float)
    parts = [tube(outside, 7.9, -half + 2, half - 2, 28), tube(8, size / 2, -half - 1.5, half + 1.5, 14), tube(outside - 4, 7.9, -half - .5, half + .5, 20)]
    length = bolt_to - bolt_from
    fixing = [bolt(size, length, washer=26).translate((0, 0, bolt_from)), nut(size, bolt_to - 16, 26)]
    if bolt_to - 18 > -bolt_from + 1:
        fixing.append(tube(12.5, 6, -bolt_from - 2.2, bolt_to - 18, 24))       # washers and the toothed plate between bracket and nut
    return put(union([*parts, *fixing]), at, axis, x)


def lower_bushes():
    """Both bushes of a lower arm, in the arm's frame."""
    w = M.LOWER_WIDTH / 2
    rear = _bush((0, 0, 0), (-1, 0, 0), w - .5, 21.9, -37, 68)                 # M12 x 105 and M12 x 145, catalogue p. 136
    front = _bush((0, 0, LOW_LENGTH), (-1, 0, 0), w - .5, 18.9, -52, 93)
    return union([rear, front])


def upper_arm():
    n, w, t = M.UPPER_LENGTH, 27.0, 3.0
    top = [(-27, 2), (-22, 17), (-6, 27), (14, 26), (62, 20), (n - 74, 13), (n - 40, 14), (n - 12, 25), (n + 8, 25), (n + 23, 12), (n + 26, -4)]
    low = [(n + 18, -20), (n, -26), (n - 24, -23), (n - 44, -20), (46, -24), (22, -25), (0, -28), (-18, -21)]
    shape = _side(top + low, 5)
    outer = shape.extrude(2 * w).translate((0, 0, -w)).transform(SIDEWAYS)
    inner = shape.offset(-t).extrude(2 * (w - t)).translate((0, 0, -w + t)).transform(SIDEWAYS)
    under = box(-w + t, w - t, -60, -8, -60, n + 60)                       # open below
    ends = [box(-w + t, w - t, -60, 60, -60, 30), box(-w + t, w - t, -60, 60, n + 10, n + 60)]
    eye = rod(22.5, (-w, 0, n), (w, 0, n), 36) - rod(19.0, (-60, 0, n), (60, 0, n), 36)
    holes = [rod(6.3, (-60, 0, 0), (60, 0, 0), 18), rod(19.0, (-60, 0, n), (60, 0, n), 36)]
    lip = (shape ^ _side([(-60, -60), (n + 60, -60), (n + 60, -17), (-60, -17)])).extrude(2 * w + 12).translate((0, 0, -w - 6)).transform(SIDEWAYS)
    lip = (lip - shape.offset(-t).extrude(2 * w + 40).translate((0, 0, -w - 20)).transform(SIDEWAYS)) ^ box(-w - 6, w + 6, -60, 0, 30, n - 30)
    return union([cut(union([outer - inner, lip]), under, *ends, *holes), eye])


def upper_place(side):
    way = UP_WAY * [side, 1, 1]
    return frame(UP_REAR * [side, 1, 1], way, np.cross((0, 1, 0), way))


def upper_bushes():
    """Bush in the axle's eye and bush in the arm's front end, in the arm's frame."""
    rear = _bush((0, 0, 0), (-1, 0, 0), 19.5, 19.9, -29.5, 46.5)                    # M12 x 76 and M12 x 108
    front = _bush((0, 0, M.UPPER_LENGTH), (-1, 0, 0), 26.5, 18.9, -36, 72)
    return union([rear, front])


def spring():
    """Its lowest coil is small and sits round the cone on the arm; it lies flat, like the uppermost one."""
    y0, y1 = M.SPRING_Y
    turns, wide, small, w = M.SPRING_TURNS, M.SPRING_R, M.SPRING_SMALL, M.SPRING_WIRE / 2
    a = np.linspace(0, turns, int(turns * 20) + 1)
    radius = small + (wide - small) * np.clip((a - .55) / .95, 0, 1)
    flat = .8                                                              # turns that lie still at either end
    rise = np.clip((a - flat) / (turns - 2 * flat), 0, 1)
    dead = 2 * w * (np.clip(a, 0, flat) * .45 + np.clip(a - (turns - flat), 0, flat) * .95)
    height = w + dead + rise * (y1 - y0 - 2 * w - 2 * w * flat * 1.4)
    path = np.c_[radius * np.cos(a * TAU), radius * np.sin(a * TAU), height]
    return put(swept(path, ring_points(w, 8)), (M.SPRING_AT[0], y0, M.SPRING_AT[1]), (0, 1, 0), (1, 0, 0))


def shock():
    """A twin-tube shock absorber: eye on the axle's stud, its dust tube up to the body."""
    low, way = np.array(M.SHOCK_LOW), np.array(M.SHOCK_WAY) / np.linalg.norm(M.SHOCK_WAY)
    n, r = M.SHOCK_LENGTH, M.SHOCK_D / 2
    back = np.array([0, 0, -1.0])
    high = low + n * way

    def eye(at, bore, long):
        return rod(17.5, at - (long / 2 - 1.5) * back, at + (long / 2 - 1.5) * back, 32) + rod(bore / 2 + 3, at - long / 2 * back, at + long / 2 * back, 20) - rod(bore / 2 + .1, at - 30 * back, at + 30 * back, 18)
    body = turned([(0, 16.5), (9, 16.5), (14, 19), (r - 1, 25), (r, 28), (r, 236), (0, 236)], 40)
    dust = turned([(r + 2.2, 168), (r + 3.6, 168), (r + 3.6, n - 30), (r, n - 24), (8, n - 17), (0, n - 17), (0, n - 26), (r + 2.2, n - 32)], 40)
    (bore, long), (bore_up, long_up) = M.SHOCK_EYES
    washer = rod(16, low + long / 2 * back, low + (long / 2 + 3) * back, 28) - rod(6.3, low, low + 30 * back, 16)
    lock = put(nut(12), low + (long / 2 + 3) * back, back) - rod(6.1, low, low + 60 * back, 16)
    fix = [put(bolt(10, 55, washer=22), high + (long_up / 2 + 2) * back, -back), put(nut(10, 0, 22), high - (long_up / 2 + 2) * back, -back)]      # M10 x 55, catalogue p. 138
    inside = union([body, dust, cylinder(6, 230, n - 14, 16)]).transform(shock_place()) - rod(bore / 2 + .1, low - 30 * back, low + 30 * back, 18) - rod(bore_up / 2 + .1, high - 30 * back, high + 30 * back, 18)
    return union([inside, eye(low, bore, long), eye(high, bore_up, long_up), washer, lock, *fix])


def shock_place():
    """z up along the shock absorber, y backwards along the axle's stud."""
    way = np.array(M.SHOCK_WAY) / np.linalg.norm(M.SHOCK_WAY)
    back = np.array([0, 0, -1.0]) - way * -way[2]
    back /= np.linalg.norm(back)
    return np.c_[np.cross(back, way), back, way, np.array(M.SHOCK_LOW)]


def anti_roll_bar():
    """One bar across behind the axle; its ends run forwards under the lower arms, held by a clamp and a nut."""
    half = np.array(M.BAR, float)
    whole = np.vstack([half[:0:-1] * [-1, 1, 1], half])
    r = M.BAR_D / 2
    body = wire(whole, r, 15, 10)
    parts = [body]
    for s in (-1, 1):
        end, front = half[-1] * [s, 1, 1], np.array(M.BAR_FRONT) * [s, 1, 1]
        parts += [rod(r, end - [0, 0, 2], end + [0, 0, 40], 12), rod(5, end + [0, 0, 38], front, 12),
                  rod(14, end + [0, 0, 6], end + [0, 0, 30], 24), rod(16.5, end + [0, 0, 1], end + [0, 0, 5], 24),       # rubber and washer in the clamp
                  put(nut(10, 0, 24), front - [0, 0, 12], (0, 0, 1)), rod(12, front - [0, 0, 42], front - [0, 0, 16], 20)]
        for (y, z), at in zip(M.BAR_BOLTS, (end[2] + 18, front[2] - 28)):                     # bracket and its bolt through the arm's sides
            x = end[0]
            parts.append(hull(rod(15.5, (x, end[1], at - 9), (x, end[1], at + 9), 24), rod(9, (x - 14, y, z), (x + 14, y, z), 20)) - rod(12, (x, end[1], at - 20), (x, end[1], at + 20), 20))
            share = (z - M.LOWER_REAR[2]) / (M.LOWER_FRONT[2] - M.LOWER_REAR[2])
            middle = (M.LOWER_REAR[0] + share * (M.LOWER_FRONT[0] - M.LOWER_REAR[0])) * s
            parts += [rod(5, (middle - 40, y, z), (middle + 40, y, z), 14), put(hexagon(16, 0, 6.5), (middle - s * 35.2, y, z), (s, 0, 0)), put(hexagon(16, 0, 6.5), (middle + s * 28.7, y, z), (s, 0, 0))]
    return union(parts)


def bump_rubber():
    """Hangs from the body above the axle tube."""
    (x, z), (y0, y1) = M.BUMP_AT, M.BUMP_Y
    h = y1 - y0
    body = turned([(0, 6), (12, 6), (19, 12), (22, 24), (21, 31), (25, 35), (27, 48), (25, 55), (29, h - 8), (29, h), (0, h)], 36)
    return put(body, (x, y0, z), (0, 1, 0), (1, 0, 0))
