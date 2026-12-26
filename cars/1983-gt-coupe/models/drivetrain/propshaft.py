"""The propeller shaft: one tube with a universal joint at either end, in the car's frame.

Frame of each joint: its centre, z along the shaft towards the front. The fork on the shaft holds the caps that lie on its
x axis, the partner's fork those on its y axis.
"""
import numpy as np

import measurements as M
from shapes import box, cut, cylinder, frame, outline, prism, put, rod, splined, tube, turned, union

FRONT, REAR = M.joints()
WAY = (FRONT - REAR) / np.linalg.norm(FRONT - REAR)
LENGTH = float(np.linalg.norm(FRONT - REAR))
HALF, CAP = M.CROSS_SPAN / 2, M.CROSS_D / 2


def ears(base, inner=17.0):
    """The two ears of a fork standing on z = base (negative) and holding caps along x at z = 0."""
    side = lambda s: (prism(outline([(-20, base), (20, base), (18, 0), (14, 13), (0, 18.5), (-14, 13), (-18, 0)], 6), inner, HALF + 1.5)
                      .transform(np.array([[0, 0, s * 1.0, 0], [1, 0, 0, 0], [0, 1.0, 0, 0]] if s > 0 else [[0, 0, -1.0, 0], [-1, 0, 0, 0], [0, 1.0, 0, 0]])))
    body = union([side(1), side(-1)]) ^ cylinder(HALF + 3.5, base - 5, 30, 48)
    return body - rod(CAP + .05, (-60, 0, 0), (60, 0, 0), 28)


def shaft():
    r = M.TUBE_D / 2
    a, b = 45.0, LENGTH - 45.0
    body = tube(r, r - 1.8, a, b, 56)
    ends = []
    for z, s in ((0, 1), (LENGTH, -1)):
        plug = turned([(0, 24), (30, 24), (r - 4, 36), (r - 1.8, 40), (r - 1.8, 54), (r - 8, 54), (r - 10, 42), (0, 34)], 48)
        yoke = union([plug, ears(-36).rotate((180, 0, 0)) - cylinder(16.5, -10, 24, 32)])
        yoke = yoke if s > 0 else yoke.rotate((180, 0, 0))
        ends.append(yoke.translate((0, 0, z)))
    weight = box(-14, 14, r - .5, r + 2.6, a + 60, a + 82)                 # balance weight
    return put(union([body, *ends, weight]), REAR, WAY)


def cross():
    """The spider of a joint with its four needle bearings, standing in its own frame."""
    parts = [rod(8, (-HALF + 4, 0, 0), (HALF - 4, 0, 0), 20), rod(8, (0, -HALF + 4, 0), (0, HALF - 4, 0), 20), cylinder(11, -9, 9, 24)]
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        way = np.array([x, y, 0.0])
        parts += [rod(CAP, way * (HALF - 14), way * HALF, 28), rod(CAP - 2, way * (HALF - 18), way * (HALF - 14), 24)]
    return union(parts)


def cross_place(front, turned_by=0.0):
    """Where a joint's cross stands: its x axis with the propshaft's fork, its y axis square to the partner's axis as well.

    turned_by: radians the propshaft has turned, right-handed about its axis pointing backwards."""
    centre = FRONT if front else REAR
    partner = -M.gearbox_frame()[1][:, 2] if front else M.pinion_frame()[1][:, 2]
    rest = frame(centre, WAY)
    x = np.cos(turned_by) * rest[:, 0] - np.sin(turned_by) * rest[:, 1]
    y = np.cross(partner, x)
    y /= np.linalg.norm(y)
    return np.c_[x, y, np.cross(x, y), centre]


def slip_yoke():
    """Splined on the gearbox's main shaft; it slides when the axle moves. In the gearbox's frame, joint at FRONT_JOINT_S.

    Its fork stands upright like the rest of the propshaft, while its splines meet the leaning main shaft."""
    s = M.FRONT_JOINT_S
    neck = turned([(0, s - 150), (M.OUTPUT_SEAL[0] / 2, s - 150), (M.OUTPUT_SEAL[0] / 2, s - 52), (24, s - 46), (33, s - 40), (33, s - 27), (0, s - 27)], 44)
    dust = tube(35, 24, s - 50, s - 46, 44)
    fork = ears(-34).rotate((0, 0, 90 + M.lean())).translate((0, 0, s))
    bore = splined(M.OUTPUT_SPLINES, M.OUTPUT_D / 2 + .15, M.OUTPUT_D / 2 - 1.15, s - 160, s - 48, .015)
    return cut(union([neck, dust, fork]), bore)


def pinion_flange():
    """The yoke on the pinion's splines, in the pinion's frame (axis at PINION_X, -HYPOID)."""
    j = M.REAR_JOINT
    seat = M.PINION_SEAL[0] / 2 - .1
    hub = turned([(0, M.NOSE_END - 24.8), (seat, M.NOSE_END - 24.8), (seat, j - 38), (30, j - 34), (33, j - 30), (33, j - 25), (0, j - 25)], 44)
    shield = turned([(19, M.NOSE_END + 1.2), (M.NOSE_R - 2, M.NOSE_END + 1.2), (M.NOSE_R - 2, M.NOSE_END + 3.4), (19, M.NOSE_END + 3.4)], 48)
    fork = ears(-34).rotate((0, 0, 90)).translate((0, 0, j))
    nut_room = cylinder(18.5, j - 34, j, 28)
    body = cut(union([hub, shield, fork]), splined(M.PINION_SPLINES, 14.3, 13.0, 170, j - 33, .015), nut_room)
    return body.translate((M.PINION_X, -M.HYPOID, 0))
