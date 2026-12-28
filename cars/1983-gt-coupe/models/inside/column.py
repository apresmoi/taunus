"""What sits on the steering column: the two halves of its cover, ignition lock and switch, and the three stalks."""
import numpy as np

import measurements as M
from part import Part
from shapes import Frame, box, curve, cylinder, ease, join, loft, merge, plate, rect, skin, smooth, soft_max, turned, unit, vec

_lean, _yaw = np.radians(M.COLUMN_LEAN), np.radians(M.COLUMN_YAW)
ALONG = vec(-np.sin(_yaw) * np.cos(_lean), -np.sin(_lean), np.cos(_yaw) * np.cos(_lean))       # away from the driver
COLUMN = Frame(M.COLUMN_AT, x=np.cross((0, 1, 0), ALONG), z=ALONG)                             # x across to the driver's side, y up, z along
LOCK = Frame(M.LOCK_AT, y=(0, 1, 0), z=M.LOCK_WAY)                                             # z out of the lock


def funnel(more, low, high):
    """The funnel in which the lock sits, as a full body; more makes it wider."""
    r = 17.2 + more
    return LOCK.put(turned([(0, low), (r, low), (r, -6), (r + .55 * (high + 6), high), (0, high)], 36).scale((1.45, 1, 1)))


def cover():
    """Both halves of the cover: a soft body, hollowed, with clean cuts for the wheel, the lock, the stalks and the joint."""
    right, left, top, low = (curve(line) for line in (M.COVER_RIGHT, M.COVER_LEFT, M.COVER_TOP, M.COVER_LOW))

    def body(p):
        a, b, t = COLUMN.local(p).T
        x0, x1, y0, y1 = right(t), left(t), low(t), top(t)
        half = np.stack([(x1 - x0) / 2, (y1 - y0) / 2], 1)
        r = np.minimum(half.min(1) * .82, 34 + .12 * np.maximum(t - 140, 0))
        d = np.abs(np.stack([a - (x0 + x1) / 2, b - (y0 + y1) / 2], 1)) - half + r[:, None]
        return np.minimum(d.max(1), 0) + np.linalg.norm(np.maximum(d, 0), axis=1) - r, t

    def outside(p, lock=True):
        out, t = body(p)
        out = np.maximum(soft_max(out * .93, M.COVER_FROM - 1.5 - t, 5), t - 306)
        k = LOCK.local(p)
        cone = np.hypot(k[:, 0] / 1.45, k[:, 1]) - (17.2 + .55 * np.maximum(k[:, 2] + 6, 0))
        return soft_max(out, -np.maximum(cone, -6 - k[:, 2]), 5) if lock else out

    def inside(p):
        out, t = body(p)
        return np.maximum(out + 4.2, np.maximum(100 - t, t - 330))
    lo, hi = vec(150, 600, 340), vec(440, 860, 640)
    outer, full, cavity = (skin(f, lo, hi, 2.4, n, solid=True) for f, n in ((outside, 3400), (lambda p: outside(p, False), 1600), (inside, 1700)))
    walls = join(funnel(4, -10, 90) - funnel(0, -6, 91), funnel(4, -10, -6) - LOCK.put(cylinder(17, -20, 0, 32))) ^ full
    shell = join(outer - cavity, walls)
    for path in (M.STALK_WIPER, M.STALK_LIGHT, M.STALK_INDICATOR):                              # slots for the stalks
        a, b, t = COLUMN.local(np.array(path[1], float))
        shell = shell - COLUMN.put(box(np.sign(a) * 26, np.sign(a) * 120, b - 11, b + 11, t - 9, t + 9, 2))
    half = lambda y0, y1, end: shell ^ COLUMN.put(box(-200, 200, y0, y1, M.COVER_FROM, end))
    return half(M.COVER_SPLIT + .5, 200, M.COVER_TO[0]), half(-200, M.COVER_SPLIT - .5, M.COVER_TO[1])


def lock():
    """The barrel with its ring, and the housing that grips the column."""
    ring = turned([(M.LOCK_CORE_R + .5, -5), (M.LOCK_R, -5), (M.LOCK_R, 2.4), (M.LOCK_R - 1.4, 4), (M.LOCK_CORE_R + 1, 4), (M.LOCK_CORE_R + .5, 2.8)], 40)
    core = cylinder(M.LOCK_CORE_R, -16, 3, 32, .5) - plate(rect(-6.6, 6.6, -1.9, 1.9, .4), 1.4, 4) - box(-5.2, 5.2, -.7, .7, -5, 4)
    # Diagonal keyway and deep shadow at its mouth in 162325 and 162335 (angle estimated).
    core = core.rotate((0, 0, 35))
    marks = [box(M.LOCK_R - 3.2, M.LOCK_R - 1.6, -.3, .3, 3.6, 4.3).rotate((0, 0, a)) for a in (200, 150, 118, 92)]
    barrel = cylinder(12.6, -M.LOCK_LONG + 16, -4, 32)
    body = box(-16, 15, -14, 16, -M.LOCK_LONG + 14, -22, 3)
    return LOCK.put(join(ring, core, *marks, barrel, body))


def switch():
    """The electrical part on the inner end of the lock."""
    z = -M.LOCK_LONG + 13.6
    body = join(cylinder(16.5, z - 17, z, 28, 1.2), box(-20, 20, -7, 7, z - 6, z, 1))
    pins = [box(-3 + 7 * np.cos(a) - .4, -3 + 7 * np.cos(a) + .4, 8 * np.sin(a) - 3, 8 * np.sin(a) + 3, z - 26, z - 16) for a in np.arange(7) * 2 * np.pi / 7]
    return LOCK.put(join(body, *pins))


def stalk(path, wide, thick, shaft, tip, up=(0, 1, 0)):
    """A stalk: a thin shaft that becomes a flat handle with a block at its end."""
    line = smooth(path, 7)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    grow = ease((s - (s[-1] - shaft)) / 24)
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    ring = np.c_[np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .55, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55]       # a rounded oblong
    across = unit(np.cross(up, unit(np.gradient(line, axis=0))))
    ups = np.cross(unit(np.gradient(line, axis=0)), across)
    end = ease((s[-1] - s) / 5 + .55)
    rows = []
    for i, c in enumerate(line):
        w, h = (4.2 + (thick / 2 - 4.2) * grow[i]) * end[i], (4.2 + (wide / 2 - 4.2) * grow[i]) * end[i]
        rows.append(c + ring[:, :1] * w * across[i] + ring[:, 1:] * h * ups[i])
    block = Frame(line[-1], x=across[-1], z=line[-1] - line[-3]).put(plate(rect(-thick / 2 - .8, thick / 2 + .8, -wide / 2 - .8, wide / 2 + .8, 3.4), -tip, .5, 2))
    if path == M.STALK_LIGHT:
        # Small hollow rectangular end, unlike the broad wiper paddle (162335, estimated).
        end_frame = Frame(line[-1], x=across[-1], z=line[-1] - line[-3])
        block = block - end_frame.put(box(-4, 4, -2.5, 2.5, -3, 2))
        rows = rows[:-1]
    return merge(loft(rows), block)


def switch_body(paths, side):
    """The block with the contacts that the stalks move, beside the column."""
    root = np.mean([p[0] for p in paths], axis=0)
    q = COLUMN.local(root)
    half = 16 if len(paths) > 1 else 11
    c = box(-13, 13, -20, 20, max(q[2] - half, M.COVER_FROM + 3), q[2] + half, 2).translate((side * 44, q[1], 0))          # clear of the wheel's collar
    return COLUMN.put(join(c, box(side * 26, side * 34, q[1] - 14, q[1] + 14, q[2] - 6, q[2] + 6)))


def parts():
    halves = cover()
    for upper in (True, False):
        yield Part(f"column-cover-{'upper' if upper else 'lower'}", f"Steering column cover, {'upper' if upper else 'lower'} half", f"Cubierta de columna de dirección, mitad {'superior' if upper else 'inferior'}",
                   halves[0 if upper else 1], "black plastic", "scan", "right side, top and underside measured on the stereo reconstruction, 3 to 4 mm; left side from one photo", [(175, "1" if upper else "2")], crease=35)
    yield Part("ignition-lock", "Ignition lock", "Cerradura de encendido y traba de volante", lock(), "chromed metal", "scan", "ring measured in twelve photos, 3 mm; its housing from the drawing", [(177, "13"), (177, "16")])
    yield Part("ignition-switch", "Ignition switch", "Interruptor de encendido", switch(), "black plastic", "drawing", "on the inner end of the lock, hidden by the cover", [(177, "10")])
    yield Part("indicator-stalk", "Indicator stalk, with the horn button", "Llave de luz de giro y bocina", merge(stalk(M.STALK_INDICATOR, 21, 11, 104, 16), switch_body([M.STALK_INDICATOR], 1)), "black plastic", "scan", "its end measured in two photos, 10 mm", [(177, "8")])
    yield Part("light-wiper-stalks", "Light and wiper stalks", "Llaves de luces y limpiaparabrisas", merge(stalk(M.STALK_WIPER, 19, 13, 68, 16), stalk(M.STALK_LIGHT, 10, 13, 60, 12), switch_body([M.STALK_WIPER, M.STALK_LIGHT], -1)), "black plastic", "scan",
               "ends measured in up to eight photos, 5 mm; their roots 10 mm; paddle thickness estimated from 162335", [(177, "9")])
